"""
Schwab CSV Parser Module
Parses three types of Schwab/TD Ameritrade CSV exports:
1. Transaction History (account activity)
2. Realized Gains/Loss Report
3. Positions (current holdings)

Outputs structured JSON optimized for LLM invoice generation.
"""

import csv
import json
import re
from datetime import datetime
from typing import Dict, List, Optional, Any
from decimal import Decimal


class TransactionHistoryParser:
    """Parses Schwab Transaction History CSV exports."""

    def __init__(self, csv_file_path: str):
        self.csv_file_path = csv_file_path
        self.data = {
            "account_number": None,
            "period_start": None,
            "period_end": None,
            "executed_trades": [],
            "current_positions": {
                "equities": [],
                "options": []
            },
            "account_summary": {
                "net_liquidating_value": None
            }
        }

    def parse(self) -> Dict[str, Any]:
        """Parse the transaction history CSV file."""
        with open(self.csv_file_path, 'r', encoding='utf-8-sig') as f:
            content = f.read()

        # Extract account number and date range from header
        self._extract_header_info(content)

        # Parse CSV content
        lines = content.strip().split('\n')
        self._parse_transactions(lines)

        return self.data

    def _extract_header_info(self, content: str):
        """Extract account number and date range from header."""
        # Look for date patterns like "10/05/25 - 11/03/25"
        date_pattern = r'(\d{1,2}/\d{1,2}/\d{2,4})\s*-\s*(\d{1,2}/\d{1,2}/\d{2,4})'
        date_match = re.search(date_pattern, content)
        if date_match:
            self.data["period_start"] = date_match.group(1)
            self.data["period_end"] = date_match.group(2)

        # Look for account number (typically 8-10 digits)
        account_pattern = r'Account[:\s]+(\d{8,10})'
        account_match = re.search(account_pattern, content, re.IGNORECASE)
        if account_match:
            self.data["account_number"] = account_match.group(1)

    def _parse_transactions(self, lines: List[str]):
        """Parse transaction data from CSV lines."""
        reader = csv.DictReader(lines)

        for row in reader:
            if not row:
                continue

            # Check if this is a trade execution row
            if self._is_trade_row(row):
                trade = self._parse_trade_row(row)
                if trade:
                    self.data["executed_trades"].append(trade)

            # Check if this is an account summary row
            if self._is_summary_row(row):
                self._parse_summary_row(row)

    def _is_trade_row(self, row: Dict[str, str]) -> bool:
        """Determine if row represents a trade execution."""
        # Look for key columns that indicate a trade
        trade_indicators = ['Date', 'Type', 'Side', 'Symbol', 'Qty', 'Price']
        return any(indicator in row for indicator in trade_indicators)

    def _parse_trade_row(self, row: Dict[str, str]) -> Optional[Dict[str, Any]]:
        """Parse a single trade row into structured format."""
        try:
            trade = {
                "date": row.get('Date', '').strip(),
                "type": row.get('Type', '').strip(),  # SINGLE, VERTICAL, CUSTOM, CALENDAR, STOCK
                "side": row.get('Side', '').strip(),  # BUY, SELL
                "quantity": self._parse_number(row.get('Qty', '0')),
                "position_effect": row.get('Pos Effect', '').strip(),  # TO OPEN, TO CLOSE
                "symbol": row.get('Symbol', '').strip(),
                "expiration": row.get('Exp', '').strip(),
                "strike": self._parse_number(row.get('Strike', '0')),
                "option_type": row.get('Type', '').strip() if 'CALL' in str(row) or 'PUT' in str(row) else None,
                "price": self._parse_number(row.get('Price', '0')),
                "description": row.get('Description', '').strip()
            }

            # Calculate premium for options
            if trade["type"] in ["SINGLE", "VERTICAL", "CUSTOM", "CALENDAR"]:
                trade["premium"] = float(trade["quantity"]) * float(trade["price"]) * 100

            return trade
        except Exception as e:
            print(f"Error parsing trade row: {e}")
            return None

    def _is_summary_row(self, row: Dict[str, str]) -> bool:
        """Check if row contains account summary data."""
        return 'Net Liquidating Value' in str(row) or 'Account Value' in str(row)

    def _parse_summary_row(self, row: Dict[str, str]):
        """Parse account summary information."""
        for key, value in row.items():
            if key and ('Net Liquidating Value' in key or 'Account Value' in key):
                self.data["account_summary"]["net_liquidating_value"] = self._parse_number(value)

    @staticmethod
    def _parse_number(value: str) -> float:
        """Parse a numeric string, handling currency symbols and commas."""
        if not value:
            return 0.0
        # Remove currency symbols, commas, and whitespace
        cleaned = re.sub(r'[$,\s]', '', str(value))
        try:
            return float(cleaned)
        except ValueError:
            return 0.0


class RealizedGainsParser:
    """Parses Schwab Realized Gains/Loss Report CSV exports."""

    def __init__(self, csv_file_path: str):
        self.csv_file_path = csv_file_path
        self.data = {
            "period_start": None,
            "period_end": None,
            "realized_positions": [],
            "summary": {
                "total_gains": 0.0,
                "total_losses": 0.0,
                "net_gain_loss": 0.0,
                "wash_sale_disallowed": 0.0
            }
        }

    def parse(self) -> Dict[str, Any]:
        """Parse the realized gains CSV file."""
        with open(self.csv_file_path, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)

            total_gains = 0.0
            total_losses = 0.0
            wash_sale_total = 0.0

            for row in reader:
                if not row:
                    continue

                position = self._parse_position_row(row)
                if position:
                    self.data["realized_positions"].append(position)

                    # Accumulate totals
                    gain_loss = position["total_gain_loss"]
                    if gain_loss > 0:
                        total_gains += gain_loss
                    else:
                        total_losses += gain_loss

                    wash_sale_total += position.get("disallowed_loss", 0.0)

            # Update summary
            self.data["summary"]["total_gains"] = total_gains
            self.data["summary"]["total_losses"] = total_losses
            self.data["summary"]["net_gain_loss"] = total_gains + total_losses
            self.data["summary"]["wash_sale_disallowed"] = wash_sale_total

        return self.data

    def _parse_position_row(self, row: Dict[str, str]) -> Optional[Dict[str, Any]]:
        """Parse a single realized position row."""
        try:
            # Extract date range from filename or row
            closed_date = row.get('Closed Date', row.get('Date Sold', '')).strip()

            position = {
                "symbol": row.get('Symbol', '').strip(),
                "name": row.get('Name', row.get('Description', '')).strip(),
                "closed_date": closed_date,
                "quantity": self._parse_number(row.get('Quantity', '0')),
                "closing_price": self._parse_number(row.get('Closing Price', row.get('Sale Price', '0'))),
                "proceeds": self._parse_number(row.get('Proceeds', '0')),
                "cost_basis": self._parse_number(row.get('Cost Basis', '0')),
                "total_gain_loss": self._parse_number(row.get('Total Gain/Loss ($)', row.get('Gain/Loss', '0'))),
                "is_wash_sale": self._is_wash_sale(row),
                "disallowed_loss": self._parse_number(row.get('Disallowed Loss', '0'))
            }

            return position
        except Exception as e:
            print(f"Error parsing realized gains row: {e}")
            return None

    def _is_wash_sale(self, row: Dict[str, str]) -> bool:
        """Determine if position involves a wash sale."""
        wash_indicators = ['Wash Sale', 'W']
        for key, value in row.items():
            if any(indicator in str(key) for indicator in wash_indicators):
                if str(value).strip().upper() in ['YES', 'Y', 'W', 'TRUE']:
                    return True
        return False

    @staticmethod
    def _parse_number(value: str) -> float:
        """Parse a numeric string, handling currency symbols, commas, and parentheses."""
        if not value:
            return 0.0
        cleaned = re.sub(r'[$,\s]', '', str(value))
        # Handle negative numbers in parentheses
        if '(' in cleaned:
            cleaned = '-' + cleaned.replace('(', '').replace(')', '')
        try:
            return float(cleaned)
        except ValueError:
            return 0.0


class PositionsParser:
    """Parses Schwab Positions (current holdings) CSV exports."""

    def __init__(self, csv_file_path: str):
        self.csv_file_path = csv_file_path
        self.data = {
            "as_of_date": None,
            "account_number": None,
            "positions": {
                "equities": [],
                "options": [],
                "other": []
            },
            "summary": {
                "total_equity_value": 0.0,
                "total_options_value": 0.0,
                "total_account_value": 0.0
            }
        }

    def parse(self) -> Dict[str, Any]:
        """Parse the positions CSV file."""
        with open(self.csv_file_path, 'r', encoding='utf-8-sig') as f:
            content = f.read()

        # Extract header info
        self._extract_header_info(content)

        # Parse positions
        lines = content.strip().split('\n')
        reader = csv.DictReader(lines)

        equity_value = 0.0
        options_value = 0.0

        for row in reader:
            if not row:
                continue

            position = self._parse_position_row(row)
            if position:
                position_type = position["type"]

                if position_type == "equity":
                    self.data["positions"]["equities"].append(position)
                    equity_value += position["market_value"]
                elif position_type == "option":
                    self.data["positions"]["options"].append(position)
                    options_value += position["market_value"]
                else:
                    self.data["positions"]["other"].append(position)

        # Update summary
        self.data["summary"]["total_equity_value"] = equity_value
        self.data["summary"]["total_options_value"] = options_value
        self.data["summary"]["total_account_value"] = equity_value + options_value

        return self.data

    def _extract_header_info(self, content: str):
        """Extract account info from header."""
        # Extract "as of" date
        date_pattern = r'as of[:\s]+(\d{1,2}/\d{1,2}/\d{2,4})'
        date_match = re.search(date_pattern, content, re.IGNORECASE)
        if date_match:
            self.data["as_of_date"] = date_match.group(1)

        # Extract account number
        account_pattern = r'Account[:\s]+(\d{8,10})'
        account_match = re.search(account_pattern, content, re.IGNORECASE)
        if account_match:
            self.data["account_number"] = account_match.group(1)

    def _parse_position_row(self, row: Dict[str, str]) -> Optional[Dict[str, Any]]:
        """Parse a single position row."""
        try:
            symbol = row.get('Symbol', '').strip()
            description = row.get('Description', '').strip()

            # Determine position type (equity, option, other)
            position_type = self._determine_position_type(symbol, description)

            quantity = self._parse_number(row.get('Quantity', '0'))
            price = self._parse_number(row.get('Price', row.get('Last', '0')))
            market_value = self._parse_number(row.get('Market Value', row.get('Value', '0')))

            # If market value not provided, calculate it
            if market_value == 0.0 and quantity != 0 and price != 0:
                if position_type == "option":
                    market_value = quantity * price * 100
                else:
                    market_value = quantity * price

            position = {
                "type": position_type,
                "symbol": symbol,
                "description": description,
                "quantity": quantity,
                "price": price,
                "market_value": market_value,
                "cost_basis": self._parse_number(row.get('Cost Basis', '0')),
                "gain_loss": self._parse_number(row.get('Gain/Loss', '0'))
            }

            # For options, extract additional details
            if position_type == "option":
                option_details = self._parse_option_details(description)
                position.update(option_details)

            return position
        except Exception as e:
            print(f"Error parsing position row: {e}")
            return None

    def _determine_position_type(self, symbol: str, description: str) -> str:
        """Determine if position is equity, option, or other."""
        option_keywords = ['CALL', 'PUT', 'C ', 'P ', ' C ', ' P ']
        combined = f"{symbol} {description}".upper()

        if any(keyword in combined for keyword in option_keywords):
            return "option"
        elif symbol and len(symbol) <= 5 and symbol.isalpha():
            return "equity"
        else:
            return "other"

    def _parse_option_details(self, description: str) -> Dict[str, Any]:
        """Extract option-specific details from description."""
        details = {
            "expiration": None,
            "strike": None,
            "option_type": None
        }

        # Try to extract expiration date (various formats)
        exp_pattern = r'(\d{1,2}/\d{1,2}/\d{2,4})|(\w{3}\s+\d{1,2},?\s+\d{2,4})'
        exp_match = re.search(exp_pattern, description)
        if exp_match:
            details["expiration"] = exp_match.group(0)

        # Extract strike price
        strike_pattern = r'\$?(\d+(?:\.\d{2})?)\s*(?:CALL|PUT|C|P)'
        strike_match = re.search(strike_pattern, description)
        if strike_match:
            details["strike"] = float(strike_match.group(1))

        # Determine option type
        if 'CALL' in description.upper() or ' C ' in description:
            details["option_type"] = "CALL"
        elif 'PUT' in description.upper() or ' P ' in description:
            details["option_type"] = "PUT"

        return details

    @staticmethod
    def _parse_number(value: str) -> float:
        """Parse a numeric string, handling currency symbols, commas, and parentheses."""
        if not value:
            return 0.0
        cleaned = re.sub(r'[$,\s]', '', str(value))
        if '(' in cleaned:
            cleaned = '-' + cleaned.replace('(', '').replace(')', '')
        try:
            return float(cleaned)
        except ValueError:
            return 0.0


class SchwabDataExtractor:
    """Main class to orchestrate parsing of all Schwab CSV exports."""

    def __init__(self):
        self.transaction_data = None
        self.realized_gains_data = None
        self.positions_data = None

    def load_transaction_history(self, csv_path: str):
        """Load and parse transaction history CSV."""
        parser = TransactionHistoryParser(csv_path)
        self.transaction_data = parser.parse()
        return self.transaction_data

    def load_realized_gains(self, csv_path: str):
        """Load and parse realized gains CSV."""
        parser = RealizedGainsParser(csv_path)
        self.realized_gains_data = parser.parse()
        return self.realized_gains_data

    def load_positions(self, csv_path: str):
        """Load and parse positions CSV."""
        parser = PositionsParser(csv_path)
        self.positions_data = parser.parse()
        return self.positions_data

    def generate_invoice_json(self,
                              client_name: str,
                              baseline_shares: int = 0,
                              starting_account_value: Optional[float] = None) -> Dict[str, Any]:
        """
        Generate comprehensive JSON structure optimized for LLM invoice generation.

        Args:
            client_name: Name of the client
            baseline_shares: Number of shares transferred from another account (exclude from performance fees)
            starting_account_value: Starting account value for period (if available)

        Returns:
            Complete JSON structure ready for LLM processing
        """
        invoice_data = {
            "client_info": {
                "name": client_name,
                "account_number": self._get_account_number(),
                "invoice_period": self._get_period()
            },
            "account_performance": {
                "beginning_value": starting_account_value,
                "ending_value": self._get_ending_value(),
                "capital_deployed": None,  # Calculated in fee_calculations
                "investment_growth": None,  # Calculated if beginning_value available
                "return_percent": None  # Calculated if beginning_value available
            },
            "trading_performance": {
                "total_realized_gains": None,  # From realized gains data
                "baseline_share_appreciation": None,  # Calculated from baseline_shares
                "adjusted_realized_gains": None,  # Total - baseline
                "win_rate": None,  # Calculated from realized gains
                "total_deployed_capital": None  # Calculated from transactions
            },
            "executed_trades": {
                "singles": [],
                "spreads": [],
                "stocks": []
            },
            "current_positions": None,  # From positions data
            "realized_positions": None,  # From realized gains data
            "fee_calculations": {
                "management_fees": {
                    "stock_management_fee": {
                        "rate": 0.0063,  # 0.63% annual
                        "rate_monthly": 0.000525,  # 0.0525% monthly
                        "stock_position_value": None,
                        "amount": None
                    },
                    "trading_activity_fee": {
                        "rate": 0.000525,  # 0.0525%
                        "deployed_capital": None,
                        "amount": None
                    }
                },
                "opening_fees": {
                    "singles": {
                        "rate": 0.025,  # 2.5%
                        "trades": [],
                        "total_premium": 0.0,
                        "amount": 0.0
                    },
                    "spreads": {
                        "rate_per_contract": 2.50,
                        "trades": [],
                        "total_contracts": 0,
                        "amount": 0.0
                    },
                    "subtotal": 0.0
                },
                "performance_fee": {
                    "rate": 0.10,  # 10%
                    "adjusted_gains": None,
                    "amount": None
                },
                "total_fees": None
            },
            "comparisons": {
                "industry_standard_2_and_20": {
                    "management_fee": None,  # 2% of ending value
                    "performance_fee": None,  # 20% of gains
                    "total": None
                },
                "savings": {
                    "amount": None,
                    "percent": None
                },
                "margin_cost_alternative": {
                    "rate": 0.12,  # 12% annualized
                    "deployed_capital": None,
                    "cost": None,
                    "savings_vs_margin": None
                }
            },
            "baseline_adjustment": {
                "baseline_shares": baseline_shares,
                "methodology": "FIFO - First shares sold assumed to be baseline shares",
                "excluded_gains": None
            }
        }

        # Populate data from parsed CSVs
        self._populate_invoice_data(invoice_data)

        # Calculate all fees
        self._calculate_fees(invoice_data)

        # Calculate comparisons
        self._calculate_comparisons(invoice_data)

        return invoice_data

    def _get_account_number(self) -> Optional[str]:
        """Get account number from any available source."""
        if self.transaction_data and self.transaction_data.get("account_number"):
            return self.transaction_data["account_number"]
        if self.positions_data and self.positions_data.get("account_number"):
            return self.positions_data["account_number"]
        return None

    def _get_period(self) -> Dict[str, str]:
        """Get invoice period from data."""
        period = {"start": None, "end": None}

        if self.transaction_data:
            period["start"] = self.transaction_data.get("period_start")
            period["end"] = self.transaction_data.get("period_end")

        if self.realized_gains_data:
            if not period["start"]:
                period["start"] = self.realized_gains_data.get("period_start")
            if not period["end"]:
                period["end"] = self.realized_gains_data.get("period_end")

        return period

    def _get_ending_value(self) -> Optional[float]:
        """Get ending account value."""
        if self.transaction_data:
            return self.transaction_data.get("account_summary", {}).get("net_liquidating_value")
        if self.positions_data:
            return self.positions_data.get("summary", {}).get("total_account_value")
        return None

    def _populate_invoice_data(self, invoice_data: Dict[str, Any]):
        """Populate invoice data from parsed CSVs."""
        # Add current positions
        if self.positions_data:
            invoice_data["current_positions"] = self.positions_data["positions"]

        # Add realized positions
        if self.realized_gains_data:
            invoice_data["realized_positions"] = self.realized_gains_data["realized_positions"]
            invoice_data["trading_performance"]["total_realized_gains"] = \
                self.realized_gains_data["summary"]["net_gain_loss"]

        # Classify and add executed trades
        if self.transaction_data:
            self._classify_trades(invoice_data)

    def _classify_trades(self, invoice_data: Dict[str, Any]):
        """Classify trades into singles, spreads, and stocks."""
        if not self.transaction_data:
            return

        trades = self.transaction_data.get("executed_trades", [])

        for trade in trades:
            trade_type = trade.get("type", "").upper()
            position_effect = trade.get("position_effect", "").upper()

            # Only process opening trades for fee calculations
            if "TO OPEN" not in position_effect:
                continue

            if trade_type == "SINGLE":
                invoice_data["executed_trades"]["singles"].append(trade)
            elif trade_type in ["VERTICAL", "CUSTOM", "CALENDAR", "DIAGONAL", "IRON CONDOR", "BUTTERFLY"]:
                invoice_data["executed_trades"]["spreads"].append(trade)
            elif trade_type == "STOCK":
                invoice_data["executed_trades"]["stocks"].append(trade)

    def _calculate_fees(self, invoice_data: Dict[str, Any]):
        """Calculate all fees based on invoice data."""
        fees = invoice_data["fee_calculations"]

        # 1. Stock Management Fee
        if self.positions_data:
            equities = self.positions_data["positions"]["equities"]
            stock_value = sum(eq["market_value"] for eq in equities)

            fees["management_fees"]["stock_management_fee"]["stock_position_value"] = stock_value
            fees["management_fees"]["stock_management_fee"]["amount"] = stock_value * 0.000525

        # 2. Trading Activity Fee - calculate deployed capital
        deployed_capital = 0.0

        # Stock purchases
        for stock_trade in invoice_data["executed_trades"]["stocks"]:
            if stock_trade["side"].upper() == "BUY":
                deployed_capital += stock_trade["quantity"] * stock_trade["price"]

        # Singles premiums
        for single in invoice_data["executed_trades"]["singles"]:
            if single["side"].upper() == "BUY":
                deployed_capital += single.get("premium", 0.0)

        # Spreads net debit/credit (simplified - actual would need multi-leg analysis)
        for spread in invoice_data["executed_trades"]["spreads"]:
            # This is simplified - real implementation would calculate net debit/credit
            deployed_capital += abs(spread.get("premium", 0.0))

        fees["management_fees"]["trading_activity_fee"]["deployed_capital"] = deployed_capital
        fees["management_fees"]["trading_activity_fee"]["amount"] = deployed_capital * 0.000525
        invoice_data["trading_performance"]["total_deployed_capital"] = deployed_capital

        # 3. Singles Opening Fees
        singles_premium_total = 0.0
        for single in invoice_data["executed_trades"]["singles"]:
            if single["side"].upper() == "BUY":
                premium = single.get("premium", 0.0)
                fee = premium * 0.025
                singles_premium_total += premium
                fees["opening_fees"]["singles"]["trades"].append({
                    "symbol": single["symbol"],
                    "quantity": single["quantity"],
                    "premium": premium,
                    "fee": fee
                })

        fees["opening_fees"]["singles"]["total_premium"] = singles_premium_total
        fees["opening_fees"]["singles"]["amount"] = singles_premium_total * 0.025

        # 4. Spreads Opening Fees
        total_contracts = 0
        for spread in invoice_data["executed_trades"]["spreads"]:
            contracts = spread["quantity"]
            fee = contracts * 2.50
            total_contracts += contracts
            fees["opening_fees"]["spreads"]["trades"].append({
                "type": spread["type"],
                "symbol": spread["symbol"],
                "contracts": contracts,
                "fee": fee
            })

        fees["opening_fees"]["spreads"]["total_contracts"] = total_contracts
        fees["opening_fees"]["spreads"]["amount"] = total_contracts * 2.50

        fees["opening_fees"]["subtotal"] = (
            fees["opening_fees"]["singles"]["amount"] +
            fees["opening_fees"]["spreads"]["amount"]
        )

        # 5. Performance Fee (with baseline adjustment)
        baseline_shares = invoice_data["baseline_adjustment"]["baseline_shares"]
        total_realized = invoice_data["trading_performance"]["total_realized_gains"] or 0.0

        # Calculate baseline exclusion if applicable
        baseline_exclusion = 0.0
        if baseline_shares > 0 and self.realized_gains_data:
            baseline_exclusion = self._calculate_baseline_exclusion(
                baseline_shares,
                self.realized_gains_data["realized_positions"]
            )

        invoice_data["baseline_adjustment"]["excluded_gains"] = baseline_exclusion
        invoice_data["trading_performance"]["baseline_share_appreciation"] = baseline_exclusion

        adjusted_gains = total_realized - baseline_exclusion
        invoice_data["trading_performance"]["adjusted_realized_gains"] = adjusted_gains

        fees["performance_fee"]["adjusted_gains"] = adjusted_gains
        fees["performance_fee"]["amount"] = max(0.0, adjusted_gains * 0.10)  # Never negative

        # 6. Total Fees
        fees["total_fees"] = (
            fees["management_fees"]["stock_management_fee"]["amount"] or 0.0 +
            fees["management_fees"]["trading_activity_fee"]["amount"] or 0.0 +
            fees["opening_fees"]["subtotal"] +
            fees["performance_fee"]["amount"] or 0.0
        )

        # Calculate account performance if beginning value available
        beginning_value = invoice_data["account_performance"]["beginning_value"]
        ending_value = invoice_data["account_performance"]["ending_value"]

        if beginning_value and ending_value:
            invoice_data["account_performance"]["investment_growth"] = ending_value - beginning_value
            invoice_data["account_performance"]["return_percent"] = \
                ((ending_value - beginning_value) / beginning_value) * 100

    def _calculate_baseline_exclusion(self, baseline_shares: int,
                                     realized_positions: List[Dict]) -> float:
        """
        Calculate P&L from baseline share sales (to be excluded from performance fees).
        Uses FIFO methodology.
        """
        exclusion = 0.0
        shares_to_exclude = baseline_shares

        # Find stock sales in realized positions
        for position in realized_positions:
            if shares_to_exclude <= 0:
                break

            # Check if this is a stock position (not an option)
            if not any(keyword in position.get("description", "").upper()
                      for keyword in ["CALL", "PUT", "OPTION"]):

                quantity = abs(position["quantity"])

                if quantity <= shares_to_exclude:
                    # Entire sale is baseline shares
                    exclusion += position["total_gain_loss"]
                    shares_to_exclude -= quantity
                else:
                    # Partial sale is baseline shares
                    proportion = shares_to_exclude / quantity
                    exclusion += position["total_gain_loss"] * proportion
                    shares_to_exclude = 0

        return exclusion

    def _calculate_comparisons(self, invoice_data: Dict[str, Any]):
        """Calculate comparison metrics (2&20, margin cost)."""
        comparisons = invoice_data["comparisons"]
        ending_value = invoice_data["account_performance"]["ending_value"]
        total_realized = invoice_data["trading_performance"]["total_realized_gains"] or 0.0
        total_fees = invoice_data["fee_calculations"]["total_fees"]
        deployed_capital = invoice_data["trading_performance"]["total_deployed_capital"]

        # Industry standard 2&20
        if ending_value:
            standard_mgmt = ending_value * 0.02  # 2% of assets
            standard_perf = max(0.0, total_realized * 0.20)  # 20% of gains
            standard_total = standard_mgmt + standard_perf

            comparisons["industry_standard_2_and_20"]["management_fee"] = standard_mgmt
            comparisons["industry_standard_2_and_20"]["performance_fee"] = standard_perf
            comparisons["industry_standard_2_and_20"]["total"] = standard_total

            if total_fees:
                comparisons["savings"]["amount"] = standard_total - total_fees
                comparisons["savings"]["percent"] = \
                    ((standard_total - total_fees) / standard_total * 100) if standard_total > 0 else 0

        # Margin cost alternative
        if deployed_capital:
            # 12% annualized, calculate for period (assume monthly)
            margin_cost = deployed_capital * 0.01  # 1% monthly approximation
            comparisons["margin_cost_alternative"]["deployed_capital"] = deployed_capital
            comparisons["margin_cost_alternative"]["cost"] = margin_cost

            if total_fees:
                comparisons["margin_cost_alternative"]["savings_vs_margin"] = margin_cost - total_fees

    def export_json(self, invoice_data: Dict[str, Any], output_path: str):
        """Export invoice data to JSON file."""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(invoice_data, f, indent=2, ensure_ascii=False)
        print(f"✓ Invoice JSON exported to: {output_path}")

    def export_pretty_json(self, invoice_data: Dict[str, Any], output_path: str):
        """Export invoice data with extra formatting for readability."""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(invoice_data, f, indent=4, ensure_ascii=False, sort_keys=False)
        print(f"✓ Pretty JSON exported to: {output_path}")


if __name__ == "__main__":
    print("Schwab CSV Parser Module")
    print("Import this module and use SchwabDataExtractor class")
    print("\nExample usage:")
    print("""
    from schwab_csv_parser import SchwabDataExtractor

    extractor = SchwabDataExtractor()
    extractor.load_transaction_history('transactions.csv')
    extractor.load_realized_gains('realized_gains.csv')
    extractor.load_positions('positions.csv')

    invoice_json = extractor.generate_invoice_json(
        client_name='John Doe',
        baseline_shares=52690,
        starting_account_value=1000000.00
    )

    extractor.export_json(invoice_json, 'invoice_data.json')
    """)
