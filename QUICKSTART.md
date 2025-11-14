# Quick Start Guide: Trading Invoice Generator

Get started generating trading advisory invoices in 5 minutes.

## Step 1: Get Your Data from Schwab

Export these three CSV files from your Schwab account:

### A. Transaction History
1. Log into Schwab
2. Go to **Accounts** → **History**
3. Select date range (e.g., 10/01/25 - 10/31/25)
4. Click **Export** → **CSV**
5. Save as `transactions.csv`

### B. Realized Gains/Loss
1. Go to **Accounts** → **Tax Center**
2. Select **Realized Gains/Loss**
3. Select same date range as above
4. Click **Export** → **CSV**
5. Save as `realized_gains.csv`

### C. Current Positions
1. Go to **Accounts** → **Positions**
2. Click **Export** → **CSV**
3. Save as `positions.csv`

## Step 2: Extract Data to JSON

Run the extractor:

```bash
python invoice_extractor.py \
    --transactions transactions.csv \
    --gains realized_gains.csv \
    --positions positions.csv \
    --client "John Doe" \
    --output invoice_data.json
```

**With baseline shares (if client transferred stock from another account):**

```bash
python invoice_extractor.py \
    --transactions transactions.csv \
    --gains realized_gains.csv \
    --positions positions.csv \
    --client "John Doe" \
    --baseline-shares 52690 \
    --starting-value 1000000.00 \
    --output invoice_data.json
```

You'll see output like:
```
✓ Loading transaction history: transactions.csv
✓ Loading realized gains: realized_gains.csv
✓ Loading current positions: positions.csv

SUMMARY
========================================
Total Realized P/L: $302,761.36
Baseline Exclusion: $185,417.66
Adjusted P/L: $117,343.70

TOTAL FEES: $21,145.97

SAVINGS vs 2&20: $204,409.30 (90.6% less)
```

## Step 3: Generate Invoice with LLM

### Option A: Manual (Recommended First Time)

```bash
python invoice_generator_llm.py \
    --json invoice_data.json \
    --api manual \
    --save-prompt prompt.txt
```

This saves the complete prompt to `prompt.txt`. Then:
1. Open `prompt.txt`
2. Copy the entire contents
3. Paste into Claude (https://claude.ai) or ChatGPT
4. The LLM will generate the Excel invoice

### Option B: Claude API (Automated)

```bash
export ANTHROPIC_API_KEY="your_api_key_here"

python invoice_generator_llm.py \
    --json invoice_data.json \
    --api claude \
    --output invoice.xlsx
```

### Option C: OpenAI API (Automated)

```bash
export OPENAI_API_KEY="your_api_key_here"

python invoice_generator_llm.py \
    --json invoice_data.json \
    --api openai \
    --model gpt-4-turbo \
    --output invoice.xlsx
```

## Step 4: Review & Send

1. Open the generated Excel file
2. Check the **Performance Summary** sheet first
3. Verify all numbers match your expectations
4. Review the **Fee Breakdown** sheet
5. Validate calculations in **Singles Detail** and **Spreads Detail**
6. Send to client!

## Testing with Examples

Before using real data, test with the provided examples:

```bash
cd examples

python ../invoice_extractor.py \
    --transactions sample_transactions.csv \
    --gains sample_realized_gains.csv \
    --positions sample_positions.csv \
    --client "Test Client" \
    --baseline-shares 2800 \
    --output test_invoice.json \
    --verbose

# Review the output
cat test_invoice.json | head -50

# Generate prompt
python ../invoice_generator_llm.py \
    --json test_invoice.json \
    --api manual \
    --save-prompt test_prompt.txt

# Check the prompt
cat test_prompt.txt
```

## Common Scenarios

### Monthly Invoice (Same Client Each Month)

Create a script `monthly_invoice.sh`:

```bash
#!/bin/bash
MONTH=$1  # e.g., "October"
CLIENT="Jane Smith"
BASELINE=52690

python invoice_extractor.py \
    --transactions "exports/${MONTH}_transactions.csv" \
    --gains "exports/${MONTH}_gains.csv" \
    --positions "exports/${MONTH}_positions.csv" \
    --client "$CLIENT" \
    --baseline-shares $BASELINE \
    --output "invoices/${MONTH}_data.json"

python invoice_generator_llm.py \
    --json "invoices/${MONTH}_data.json" \
    --api manual \
    --save-prompt "invoices/${MONTH}_prompt.txt"

echo "Done! Prompt saved to: invoices/${MONTH}_prompt.txt"
```

Usage:
```bash
chmod +x monthly_invoice.sh
./monthly_invoice.sh October
```

### New Client (No Baseline Shares)

```bash
python invoice_extractor.py \
    --gains realized_gains.csv \
    --client "New Client" \
    --output invoice_data.json
```

Just the gains report is sufficient for a basic invoice!

### Multiple Accounts

Process separately:

```bash
# Account 1
python invoice_extractor.py \
    --gains account1_gains.csv \
    --client "John Doe - Trading Account" \
    --output account1_data.json

# Account 2
python invoice_extractor.py \
    --gains account2_gains.csv \
    --client "John Doe - IRA" \
    --output account2_data.json
```

## Troubleshooting

### "File not found" error
- Check file paths are correct
- Use absolute paths if needed: `/full/path/to/file.csv`

### "No data found" or "0 trades"
- Check CSV format matches Schwab exports
- Try using `--verbose` flag to see what's being parsed
- Compare your CSV to examples in `examples/` directory

### Numbers don't look right
- Verify date ranges match across all three CSV files
- Check if baseline shares should be excluded
- Use `--verbose` to see calculations

### High fees
- Opening fees are one-time costs - normal for high-activity months
- Check if you're counting TO CLOSE trades (shouldn't be)
- Verify singles vs spreads classification

## Need Help?

1. Check `INVOICE_README.md` for detailed documentation
2. Review examples in `examples/` directory
3. Use `--help` flag on any script
4. Run with `--verbose` to see processing details

## File Organization Tip

Create this structure:

```
trading-invoices/
├── exports/           # Put Schwab CSV exports here
│   ├── october_2025/
│   ├── november_2025/
│   └── ...
├── invoices/          # Generated invoices go here
│   ├── october_2025/
│   ├── november_2025/
│   └── ...
└── scripts/           # Your automation scripts
    └── monthly_invoice.sh
```

---

**That's it!** You're ready to generate professional trading advisory invoices.

**Key Reminder**: JSON is the optimal format for LLM processing - it provides structured, unambiguous data that LLMs can accurately interpret and use to generate perfect invoices.
