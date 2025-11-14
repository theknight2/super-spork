#!/usr/bin/env python3
"""
Invoice Data Extractor for Trading Advisory Services

This script extracts data from Schwab/TD Ameritrade CSV exports and
converts it to structured JSON format optimized for LLM invoice generation.

Usage:
    python invoice_extractor.py --transactions transactions.csv \\
                               --gains realized_gains.csv \\
                               --positions positions.csv \\
                               --client "John Doe" \\
                               --output invoice_data.json

Required exports from Schwab:
1. Transaction History (transactional data)
2. Realized Gains/Loss Report
3. Positions (current holdings)
"""

import argparse
import sys
import os
from datetime import datetime
from schwab_csv_parser import SchwabDataExtractor


def main():
    parser = argparse.ArgumentParser(
        description='Extract trading data from Schwab CSVs and generate JSON for invoice creation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic extraction with all three files:
  python invoice_extractor.py \\
      --transactions account_transactions.csv \\
      --gains realized_gains.csv \\
      --positions current_positions.csv \\
      --client "John Doe" \\
      --output invoice_data.json

  # With baseline shares (transferred from another account):
  python invoice_extractor.py \\
      --transactions transactions.csv \\
      --gains gains.csv \\
      --positions positions.csv \\
      --client "Jane Smith" \\
      --baseline-shares 52690 \\
      --starting-value 1000000.00 \\
      --output october_invoice.json

  # Minimal (only realized gains required for basic invoice):
  python invoice_extractor.py \\
      --gains realized_gains.csv \\
      --client "Bob Johnson" \\
      --output basic_invoice.json
        """
    )

    # Input files
    parser.add_argument(
        '--transactions',
        type=str,
        help='Path to Transaction History CSV export from Schwab'
    )
    parser.add_argument(
        '--gains',
        type=str,
        help='Path to Realized Gains/Loss CSV export from Schwab'
    )
    parser.add_argument(
        '--positions',
        type=str,
        help='Path to Positions (current holdings) CSV export from Schwab'
    )

    # Client information
    parser.add_argument(
        '--client',
        type=str,
        required=True,
        help='Client name for the invoice'
    )
    parser.add_argument(
        '--baseline-shares',
        type=int,
        default=0,
        help='Number of shares transferred from another account (excluded from performance fees)'
    )
    parser.add_argument(
        '--starting-value',
        type=float,
        help='Starting account value for the period (enables account growth calculation)'
    )

    # Output options
    parser.add_argument(
        '--output',
        type=str,
        default='invoice_data.json',
        help='Output JSON file path (default: invoice_data.json)'
    )
    parser.add_argument(
        '--pretty',
        action='store_true',
        help='Output pretty-printed JSON with extra formatting'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Show detailed processing information'
    )

    args = parser.parse_args()

    # Validate inputs
    if not any([args.transactions, args.gains, args.positions]):
        print("ERROR: At least one CSV file must be provided")
        print("Use --help for usage information")
        sys.exit(1)

    # Check file existence
    files_to_check = [
        ('transactions', args.transactions),
        ('gains', args.gains),
        ('positions', args.positions)
    ]

    for name, path in files_to_check:
        if path and not os.path.exists(path):
            print(f"ERROR: {name} file not found: {path}")
            sys.exit(1)

    # Initialize extractor
    print("=" * 60)
    print("TRADING ADVISORY INVOICE DATA EXTRACTOR")
    print("=" * 60)
    print(f"\nClient: {args.client}")
    print(f"Output: {args.output}")
    if args.baseline_shares > 0:
        print(f"Baseline shares: {args.baseline_shares:,}")
    if args.starting_value:
        print(f"Starting value: ${args.starting_value:,.2f}")
    print()

    extractor = SchwabDataExtractor()

    # Load data files
    print("Loading CSV files...")
    print("-" * 60)

    if args.transactions:
        print(f"✓ Loading transaction history: {args.transactions}")
        try:
            extractor.load_transaction_history(args.transactions)
            if args.verbose:
                trades = extractor.transaction_data.get("executed_trades", [])
                print(f"  Found {len(trades)} executed trades")
        except Exception as e:
            print(f"ERROR loading transactions: {e}")
            if args.verbose:
                raise
            sys.exit(1)

    if args.gains:
        print(f"✓ Loading realized gains: {args.gains}")
        try:
            extractor.load_realized_gains(args.gains)
            if args.verbose:
                positions = extractor.realized_gains_data.get("realized_positions", [])
                net_gain = extractor.realized_gains_data["summary"]["net_gain_loss"]
                print(f"  Found {len(positions)} closed positions")
                print(f"  Net realized P/L: ${net_gain:,.2f}")
        except Exception as e:
            print(f"ERROR loading realized gains: {e}")
            if args.verbose:
                raise
            sys.exit(1)

    if args.positions:
        print(f"✓ Loading current positions: {args.positions}")
        try:
            extractor.load_positions(args.positions)
            if args.verbose:
                equities = extractor.positions_data["positions"]["equities"]
                options = extractor.positions_data["positions"]["options"]
                total_value = extractor.positions_data["summary"]["total_account_value"]
                print(f"  Found {len(equities)} equity positions, {len(options)} option positions")
                print(f"  Total account value: ${total_value:,.2f}")
        except Exception as e:
            print(f"ERROR loading positions: {e}")
            if args.verbose:
                raise
            sys.exit(1)

    # Generate invoice JSON
    print("\n" + "-" * 60)
    print("Generating invoice data structure...")
    try:
        invoice_data = extractor.generate_invoice_json(
            client_name=args.client,
            baseline_shares=args.baseline_shares,
            starting_account_value=args.starting_value
        )
    except Exception as e:
        print(f"ERROR generating invoice data: {e}")
        if args.verbose:
            raise
        sys.exit(1)

    # Export to JSON
    print(f"Exporting to {args.output}...")
    try:
        if args.pretty:
            extractor.export_pretty_json(invoice_data, args.output)
        else:
            extractor.export_json(invoice_data, args.output)
    except Exception as e:
        print(f"ERROR exporting JSON: {e}")
        if args.verbose:
            raise
        sys.exit(1)

    # Display summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)

    fees = invoice_data["fee_calculations"]
    perf = invoice_data["trading_performance"]

    print(f"\nAccount: {invoice_data['client_info']['account_number'] or 'N/A'}")
    print(f"Period: {invoice_data['client_info']['invoice_period']['start']} to "
          f"{invoice_data['client_info']['invoice_period']['end']}")

    print(f"\nTRADING PERFORMANCE:")
    if perf.get("total_realized_gains") is not None:
        print(f"  Total Realized P/L: ${perf['total_realized_gains']:,.2f}")

    if perf.get("baseline_share_appreciation"):
        print(f"  Baseline Exclusion: ${perf['baseline_share_appreciation']:,.2f}")
        print(f"  Adjusted P/L: ${perf['adjusted_realized_gains']:,.2f}")

    if perf.get("total_deployed_capital"):
        print(f"  Total Deployed Capital: ${perf['total_deployed_capital']:,.2f}")

    print(f"\nFEE CALCULATIONS:")
    if fees["management_fees"]["stock_management_fee"]["amount"]:
        print(f"  Stock Management Fee: ${fees['management_fees']['stock_management_fee']['amount']:,.2f}")

    if fees["management_fees"]["trading_activity_fee"]["amount"]:
        print(f"  Trading Activity Fee: ${fees['management_fees']['trading_activity_fee']['amount']:,.2f}")

    if fees["opening_fees"]["subtotal"] > 0:
        print(f"  Opening Fees: ${fees['opening_fees']['subtotal']:,.2f}")
        if fees["opening_fees"]["singles"]["amount"] > 0:
            print(f"    - Singles: ${fees['opening_fees']['singles']['amount']:,.2f}")
        if fees["opening_fees"]["spreads"]["amount"] > 0:
            print(f"    - Spreads: ${fees['opening_fees']['spreads']['amount']:,.2f}")

    if fees["performance_fee"]["amount"]:
        print(f"  Performance Fee: ${fees['performance_fee']['amount']:,.2f}")

    if fees["total_fees"]:
        print(f"\n  TOTAL FEES: ${fees['total_fees']:,.2f}")

    # Show comparisons if available
    comparisons = invoice_data["comparisons"]
    if comparisons["industry_standard_2_and_20"]["total"]:
        print(f"\nCOMPARISONS:")
        print(f"  Industry Standard (2&20): ${comparisons['industry_standard_2_and_20']['total']:,.2f}")
        print(f"  Your Fees: ${fees['total_fees']:,.2f}")
        print(f"  SAVINGS: ${comparisons['savings']['amount']:,.2f} "
              f"({comparisons['savings']['percent']:.1f}% less)")

    print("\n" + "=" * 60)
    print(f"✓ Invoice data ready for LLM processing")
    print(f"✓ JSON file saved: {args.output}")
    print("=" * 60)

    # Next steps
    print("\nNEXT STEPS:")
    print("1. Review the generated JSON file to ensure accuracy")
    print("2. Use the JSON with your LLM invoice generator")
    print("3. Or send the JSON directly to an LLM with the master prompt")
    print("\nFor LLM processing, use a prompt like:")
    print('  "Generate a detailed trading advisory invoice using the attached JSON data"')
    print()


if __name__ == "__main__":
    main()
