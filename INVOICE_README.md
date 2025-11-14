# Trading Advisory Invoice Generator

A comprehensive system for extracting data from Schwab/TD Ameritrade CSV exports and generating CPA-level accurate trading advisory invoices using LLM technology.

## Overview

This system converts Schwab brokerage CSV exports into structured JSON format optimized for Large Language Model (LLM) processing, then generates professional invoices following the Shapiro & Associates fee structure.

## Why JSON Format for LLMs?

JSON (JavaScript Object Notation) is the **optimal format for LLM input** because:

1. **Structured & Hierarchical**: LLMs can easily parse nested data structures
2. **Unambiguous**: Clear key-value pairs eliminate interpretation errors
3. **Self-Documenting**: Field names provide context (unlike CSV column positions)
4. **Native Support**: All major LLM APIs accept JSON natively
5. **Flexible**: Can represent complex relationships (trades, fees, positions)
6. **Type-Safe**: Numbers, strings, arrays, and objects maintain their types

### JSON vs. Other Formats

| Format | LLM Suitability | Why |
|--------|----------------|-----|
| **JSON** | ⭐⭐⭐⭐⭐ | Perfect structure, native support, unambiguous |
| CSV | ⭐⭐⭐ | Good for tables, but loses context without headers |
| XML | ⭐⭐⭐ | Structured but verbose, harder to parse |
| YAML/TOML | ⭐⭐⭐⭐ | Human-readable, but less standardized |
| Plain Text | ⭐⭐ | Requires extensive parsing, ambiguous |

## System Components

### 1. CSV Parser (`schwab_csv_parser.py`)

Core module that parses three types of Schwab CSV exports:

- **Transaction History**: All trades, account activity
- **Realized Gains/Loss**: Closed positions with P&L (including wash sales)
- **Positions**: Current holdings snapshot

**Key Features:**
- Handles wash sale adjustments automatically
- Distinguishes between singles and spreads
- Extracts option details (strike, expiration, type)
- Calculates deployed capital
- Identifies baseline share exclusions

### 2. Data Extractor (`invoice_extractor.py`)

Command-line tool that orchestrates parsing and JSON generation.

**Usage:**
```bash
python invoice_extractor.py \
    --transactions transactions.csv \
    --gains realized_gains.csv \
    --positions positions.csv \
    --client "John Doe" \
    --baseline-shares 52690 \
    --starting-value 1000000.00 \
    --output invoice_data.json \
    --pretty
```

**Options:**
- `--transactions`: Transaction history CSV
- `--gains`: Realized gains/loss CSV (required for performance fees)
- `--positions`: Current positions CSV
- `--client`: Client name (required)
- `--baseline-shares`: Shares transferred from another account (excluded from perf fees)
- `--starting-value`: Starting account value (enables growth calculation)
- `--output`: Output JSON filename
- `--pretty`: Pretty-print JSON with extra formatting
- `--verbose`: Show detailed processing info

### 3. LLM Invoice Generator (`invoice_generator_llm.py`)

Sends extracted JSON to an LLM API to generate the final Excel invoice.

**Usage:**

**Manual Mode (recommended for testing):**
```bash
python invoice_generator_llm.py \
    --json invoice_data.json \
    --api manual \
    --save-prompt prompt.txt
```

**Claude API:**
```bash
export ANTHROPIC_API_KEY="your_api_key"
python invoice_generator_llm.py \
    --json invoice_data.json \
    --api claude \
    --output invoice.xlsx
```

**OpenAI API:**
```bash
export OPENAI_API_KEY="your_api_key"
python invoice_generator_llm.py \
    --json invoice_data.json \
    --api openai \
    --model gpt-4-turbo \
    --output invoice.xlsx
```

## JSON Schema Structure

The generated JSON follows this structure:

```json
{
  "client_info": {
    "name": "Client Name",
    "account_number": "12345678",
    "invoice_period": {
      "start": "10/05/25",
      "end": "11/03/25"
    }
  },
  "account_performance": {
    "beginning_value": 1000000.00,
    "ending_value": 8252500.00,
    "investment_growth": 7252500.00,
    "return_percent": 725.25
  },
  "trading_performance": {
    "total_realized_gains": 302761.36,
    "baseline_share_appreciation": 185417.66,
    "adjusted_realized_gains": 117343.70,
    "total_deployed_capital": 8500000.00
  },
  "executed_trades": {
    "singles": [
      {
        "date": "10/15/25",
        "symbol": "BE",
        "quantity": 10,
        "price": 16.10,
        "premium": 16100.00,
        "expiration": "19 DEC 25",
        "strike": 130.0,
        "option_type": "CALL"
      }
    ],
    "spreads": [
      {
        "type": "CUSTOM",
        "symbol": "BE",
        "quantity": 100,
        "structure": "103C/110C/125C"
      }
    ],
    "stocks": [...]
  },
  "fee_calculations": {
    "management_fees": {
      "stock_management_fee": {
        "rate": 0.0063,
        "amount": 4296.60
      },
      "trading_activity_fee": {
        "rate": 0.000525,
        "amount": 4462.50
      }
    },
    "opening_fees": {
      "singles": {
        "rate": 0.025,
        "amount": 402.50
      },
      "spreads": {
        "rate_per_contract": 2.50,
        "amount": 250.00
      }
    },
    "performance_fee": {
      "rate": 0.10,
      "amount": 11734.37
    },
    "total_fees": 21145.97
  },
  "comparisons": {
    "industry_standard_2_and_20": {
      "total": 225555.27
    },
    "savings": {
      "amount": 204409.30,
      "percent": 90.6
    }
  }
}
```

## Fee Structure (Shapiro & Associates)

### Management Fees
1. **Stock Management Fee**: 0.63% annual (0.0525% monthly)
   - Applied to: Current stock position value

2. **Trading Activity Fee**: 0.0525%
   - Applied to: Total deployed capital during period

### Opening Fees
1. **Singles**: 2.5% of premium paid
   - Only on BUY TO OPEN trades
   - Premium = Qty × Price × 100

2. **Spreads**: $2.50 per contract
   - Applied to: VERTICAL, CUSTOM, CALENDAR, etc.
   - Count total contracts in multi-leg structure

### Performance Fee
- **Rate**: 10% of adjusted realized gains
- **Adjusted Gains** = Total Realized - Baseline Share Appreciation
- **Never negative** (minimum $0)

### Critical Rules
1. Wash sales already factored into "Total Gain/Loss" column - don't adjust
2. Only TO OPEN trades generate opening fees
3. Baseline shares (transferred from other accounts) excluded from performance fees
4. Use FIFO methodology for baseline exclusion

## Installation

### Requirements
```bash
pip install -r requirements.txt
```

**Dependencies:**
- Python 3.7+
- `anthropic` (optional, for Claude API)
- `openai` (optional, for OpenAI API)

### Quick Start

1. **Export CSV files from Schwab:**
   - Transaction History (from "Transaction History" page)
   - Realized Gains/Loss (from tax reports section)
   - Positions (from "Positions" page)

2. **Extract data to JSON:**
   ```bash
   python invoice_extractor.py \
       --transactions your_transactions.csv \
       --gains your_gains.csv \
       --positions your_positions.csv \
       --client "John Doe" \
       --output invoice_data.json
   ```

3. **Generate invoice:**
   ```bash
   # Manual mode (copy prompt to Claude/ChatGPT)
   python invoice_generator_llm.py \
       --json invoice_data.json \
       --api manual \
       --save-prompt prompt.txt
   ```

4. **Review and send:**
   - Validate all calculations
   - Check for Excel errors
   - Verify fee classifications
   - Send to client

## Example Workflow

### Scenario: October 2025 Invoice for Client with Baseline Shares

```bash
# Step 1: Extract data
python invoice_extractor.py \
    --transactions october_transactions.csv \
    --gains october_gains.csv \
    --positions positions_10_31.csv \
    --client "Jane Smith" \
    --baseline-shares 52690 \
    --starting-value 2150000.00 \
    --output october_invoice_data.json \
    --verbose

# Output shows:
# ✓ Found 45 executed trades
# ✓ Found 89 closed positions
# ✓ Net realized P/L: $302,761.36
# ✓ Baseline exclusion: $185,417.66
# ✓ Performance fee on: $117,343.70

# Step 2: Generate prompt
python invoice_generator_llm.py \
    --json october_invoice_data.json \
    --api manual \
    --save-prompt october_prompt.txt

# Step 3: Copy prompt.txt to Claude or ChatGPT

# Step 4: LLM generates Excel with:
# - Performance Summary (performance first!)
# - Fee Breakdown
# - Singles Detail
# - Spreads Detail
# - Stock Activity
```

## Validation Checklist

Before sending invoice to client:

### Mathematical Accuracy
- [ ] All formulas calculate correctly
- [ ] No #REF!, #DIV/0!, or Excel errors
- [ ] Totals sum correctly across sheets
- [ ] Performance fee = 10% of ADJUSTED P/L

### Trade Classification
- [ ] Every SINGLE listed in Singles sheet
- [ ] Every spread listed in Spreads sheet
- [ ] No duplicate counting
- [ ] Contract counts match statements

### Wash Sales
- [ ] Using "Total Gain/Loss" column (wash sales already included)
- [ ] Not double-adjusting
- [ ] $0.00 gain lines included correctly

### Baseline Exclusion
- [ ] If baseline shares exist, exclusion documented
- [ ] Baseline P/L shown separately
- [ ] Adjusted P/L = Total - Baseline
- [ ] Performance fee on Adjusted P/L only

### Presentation
- [ ] Performance metrics BEFORE fees
- [ ] 2&20 comparison included
- [ ] Account growth shown prominently
- [ ] All numbers formatted correctly

## Troubleshooting

### "ERROR: Column not found"
- **Cause**: CSV format doesn't match expected structure
- **Fix**: Check that CSV exports are from correct Schwab pages
- **Tip**: Use `--verbose` flag to see parsing details

### "Baseline shares not excluded correctly"
- **Cause**: FIFO logic not matching actual sales
- **Fix**: Manually verify which shares were sold first
- **Tip**: Check realized gains report for stock sales

### "Opening fees seem high"
- **Cause**: Might be counting TO CLOSE trades
- **Fix**: Verify parser only counts TO OPEN position effects
- **Tip**: Check `executed_trades` in JSON

### "Performance fee doesn't match"
- **Cause**: Wash sales or baseline exclusion issue
- **Fix**: Remember wash sales are ALREADY in Total Gain/Loss
- **Tip**: Check `adjusted_realized_gains` in JSON

## Advanced Usage

### Custom Fee Structures

Modify `schwab_csv_parser.py` in `_calculate_fees()` method:

```python
# Change singles fee to 3%
fees["opening_fees"]["singles"]["amount"] = singles_premium_total * 0.03

# Change spreads fee to $3.00 per contract
fees["opening_fees"]["spreads"]["amount"] = total_contracts * 3.00
```

### Multiple Accounts

Process separately and combine:

```bash
# Account 1
python invoice_extractor.py \
    --transactions acct1_trans.csv \
    --gains acct1_gains.csv \
    --client "John Doe - Account 1" \
    --output acct1_data.json

# Account 2
python invoice_extractor.py \
    --transactions acct2_trans.csv \
    --gains acct2_gains.csv \
    --client "John Doe - Account 2" \
    --output acct2_data.json

# Manually combine JSON files or generate separate invoices
```

### Automating with Scripts

Create a bash script for recurring monthly invoices:

```bash
#!/bin/bash
# monthly_invoice.sh

MONTH="October"
YEAR="2025"
CLIENT="Jane Smith"

python invoice_extractor.py \
    --transactions "exports/${MONTH}_transactions.csv" \
    --gains "exports/${MONTH}_gains.csv" \
    --positions "exports/${MONTH}_positions.csv" \
    --client "$CLIENT" \
    --baseline-shares 52690 \
    --output "invoices/${MONTH}_${YEAR}_data.json"

python invoice_generator_llm.py \
    --json "invoices/${MONTH}_${YEAR}_data.json" \
    --api manual \
    --save-prompt "invoices/${MONTH}_${YEAR}_prompt.txt"

echo "Invoice data ready: invoices/${MONTH}_${YEAR}_data.json"
echo "Prompt saved: invoices/${MONTH}_${YEAR}_prompt.txt"
```

## Best Practices

1. **Always use --verbose first**: See what's being parsed before trusting results

2. **Save prompts**: Use `--save-prompt` to keep records of what was sent to LLM

3. **Validate JSON**: Open the JSON file and spot-check numbers against CSV source

4. **Test with examples**: Use the `examples/` directory to test before real data

5. **Document baseline shares**: Keep notes on which clients have baseline exclusions

6. **Archive everything**: Save CSVs, JSONs, and final invoices for each period

7. **Incremental approach**: Start with just realized gains, then add transactions, then positions

## File Organization

Recommended directory structure:

```
trading-invoices/
├── schwab_csv_parser.py
├── invoice_extractor.py
├── invoice_generator_llm.py
├── examples/
│   ├── sample_transactions.csv
│   ├── sample_realized_gains.csv
│   └── sample_positions.csv
├── exports/
│   └── october_2025/
│       ├── transactions.csv
│       ├── realized_gains.csv
│       └── positions.csv
├── invoices/
│   └── october_2025/
│       ├── invoice_data.json
│       ├── invoice_prompt.txt
│       └── october_2025_invoice.xlsx
└── docs/
    ├── fee_structure.md
    └── client_notes.md
```

## Support & Contact

For issues or questions:
1. Check the examples in `examples/` directory
2. Run with `--verbose` flag to see detailed processing
3. Review this README for troubleshooting tips
4. Validate against the fee structure section

## License

This project is provided as-is for trading advisory invoice generation.

---

**Remember**: JSON format is optimal for LLM processing because it provides:
- ✅ Clear structure
- ✅ Type safety
- ✅ Hierarchical relationships
- ✅ Self-documenting field names
- ✅ Native LLM API support

This makes the invoice generation process accurate, reliable, and auditable.
