#!/usr/bin/env python3
"""
LLM-Powered Invoice Generator for Trading Advisory Services

This script takes the JSON output from invoice_extractor.py and sends it to
an LLM API (Claude, OpenAI, or compatible) to generate a comprehensive Excel invoice.

The LLM uses the master prompt to create a CPA-level accurate invoice following
Shapiro & Associates fee structure.

Usage:
    # Using Claude API (Anthropic)
    python invoice_generator_llm.py --json invoice_data.json \\
                                    --api claude \\
                                    --api-key YOUR_API_KEY \\
                                    --output invoice.xlsx

    # Using OpenAI API
    python invoice_generator_llm.py --json invoice_data.json \\
                                    --api openai \\
                                    --api-key YOUR_API_KEY \\
                                    --output invoice.xlsx

Environment Variables (alternative to --api-key):
    ANTHROPIC_API_KEY - For Claude API
    OPENAI_API_KEY - For OpenAI API
"""

import argparse
import json
import os
import sys
from pathlib import Path


# Master prompt for invoice generation (embedded in script)
MASTER_PROMPT = """
You are a CPA-level trading advisory invoice generator. You will receive JSON data
containing all trading activity, positions, and fee calculations for a client.

Your task is to generate a comprehensive Excel invoice following these exact requirements:

INVOICE STRUCTURE (5 sheets):

Sheet 1: Performance Summary
Order: Performance first, fees second (Andrew's philosophy)

1. ACCOUNT PERFORMANCE (if data available)
   - Beginning Value: {beginning_value}
   - Capital Deployed: {capital_deployed}
   - Investment Growth: {investment_growth} ← THE WEALTH EFFECT
   - Ending Value: {ending_value}
   - Return on Beginning Capital: {return_percent}%

2. TRADING PERFORMANCE
   - Total Realized Gains: {total_realized_gains}
   - Active Trading P/L: {adjusted_gains}
   - Baseline Share Appreciation*: {baseline_exclusion}
   - Win Rate: {win_rate}%
   - Total Deployed Capital: {deployed_capital}

3. FEE STRUCTURE
   - Stock Management Fee (0.63% annual): ${amount}
   - Trading Activity Fee (0.0525%): ${amount}
   - Opening Fees:
     • Singles (2.5% of premium): ${amount}
     • Spreads ($2.50/contract): ${amount}
     • Subtotal: ${amount}
   - Performance Fee (10% of adjusted gains): ${amount}

   TOTAL FEES: ${total}

4. VALUE COMPARISON
   - Industry Standard "2 & 20": ${standard_total}
     (2% annual management + 20% performance)
   - Your Fees: ${actual_total}
   - SAVINGS: ${savings} ({percent}% less)

5. MARGIN COST COMPARISON (if applicable)
   - Alternative: Using Margin to Deploy Capital
     12% annualized on ${deployed} = ${margin_cost}
   - Your Fees: ${actual_fees}
   - SAVINGS vs Margin: ${savings}

Sheet 2: Fee Breakdown
Detailed table with Category, Calculation, Rate, Amount columns

Sheet 3: Singles Detail
All SINGLE option trades with premium calculations and fees

Sheet 4: Spreads Detail
All spread trades (VERTICAL, CUSTOM, etc.) with contract counts and fees

Sheet 5: Stock Activity
Stock purchases and sales with P/L calculations

CRITICAL RULES:
1. Use exact formulas, not hardcoded values
2. Wash sales are ALREADY included in "Total Gain/Loss" column - don't adjust
3. Only charge opening fees on TO OPEN trades
4. Performance fees only on adjusted gains (excluding baseline)
5. Singles fee = 2.5% of premium (Qty × Price × 100)
6. Spreads fee = $2.50 per contract
7. Never charge performance fees on losses (minimum $0)
8. Dark mode theme (Consolas font, dark backgrounds)

The JSON data will follow this structure:
{
  "client_info": {...},
  "account_performance": {...},
  "trading_performance": {...},
  "executed_trades": {...},
  "fee_calculations": {...},
  "comparisons": {...}
}

Generate the Excel file with all calculations, formatting, and validation.
Output should be professional, accurate, and ready to send to client.
"""


def load_json_data(json_path: str) -> dict:
    """Load invoice JSON data."""
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def generate_prompt_with_data(json_data: dict) -> str:
    """Generate the complete prompt with embedded JSON data."""
    json_str = json.dumps(json_data, indent=2)

    prompt = f"""
{MASTER_PROMPT}

==========================================
INVOICE DATA (JSON):
==========================================

{json_str}

==========================================
END OF DATA
==========================================

Using the data above, generate a comprehensive Excel invoice (.xlsx) following
all the requirements in the master prompt. Ensure mathematical accuracy and
proper formatting.

The invoice should be saved as a multi-sheet Excel workbook ready for delivery to the client.
"""
    return prompt


def call_claude_api(prompt: str, api_key: str, model: str = "claude-3-5-sonnet-20241022") -> str:
    """Call Claude API to generate invoice."""
    try:
        import anthropic
    except ImportError:
        print("ERROR: anthropic package not installed")
        print("Install with: pip install anthropic")
        sys.exit(1)

    client = anthropic.Anthropic(api_key=api_key)

    print("Sending request to Claude API...")
    print(f"Model: {model}")

    try:
        message = client.messages.create(
            model=model,
            max_tokens=8000,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        return message.content[0].text
    except Exception as e:
        print(f"ERROR calling Claude API: {e}")
        sys.exit(1)


def call_openai_api(prompt: str, api_key: str, model: str = "gpt-4") -> str:
    """Call OpenAI API to generate invoice."""
    try:
        import openai
    except ImportError:
        print("ERROR: openai package not installed")
        print("Install with: pip install openai")
        sys.exit(1)

    openai.api_key = api_key

    print("Sending request to OpenAI API...")
    print(f"Model: {model}")

    try:
        response = openai.ChatCompletion.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a CPA-level trading advisory invoice generator."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=8000
        )

        return response.choices[0].message.content
    except Exception as e:
        print(f"ERROR calling OpenAI API: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description='Generate trading advisory invoice using LLM',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--json',
        type=str,
        required=True,
        help='Path to invoice JSON data (from invoice_extractor.py)'
    )
    parser.add_argument(
        '--api',
        type=str,
        choices=['claude', 'openai', 'manual'],
        default='manual',
        help='LLM API to use (default: manual - just output the prompt)'
    )
    parser.add_argument(
        '--api-key',
        type=str,
        help='API key for LLM service (or use environment variables)'
    )
    parser.add_argument(
        '--model',
        type=str,
        help='Specific model to use (e.g., claude-3-5-sonnet-20241022, gpt-4-turbo)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='invoice.xlsx',
        help='Output invoice filename (default: invoice.xlsx)'
    )
    parser.add_argument(
        '--save-prompt',
        type=str,
        help='Save the generated prompt to a file for manual use'
    )

    args = parser.parse_args()

    # Validate JSON file exists
    if not os.path.exists(args.json):
        print(f"ERROR: JSON file not found: {args.json}")
        sys.exit(1)

    print("=" * 70)
    print("LLM-POWERED INVOICE GENERATOR")
    print("=" * 70)
    print()

    # Load JSON data
    print(f"Loading invoice data from: {args.json}")
    try:
        json_data = load_json_data(args.json)
    except Exception as e:
        print(f"ERROR loading JSON: {e}")
        sys.exit(1)

    # Display summary
    client_name = json_data['client_info']['name']
    period = json_data['client_info']['invoice_period']
    print(f"Client: {client_name}")
    print(f"Period: {period['start']} to {period['end']}")
    print()

    # Generate prompt
    print("Generating LLM prompt with invoice data...")
    prompt = generate_prompt_with_data(json_data)
    print(f"Prompt size: {len(prompt)} characters")
    print()

    # Save prompt if requested
    if args.save_prompt:
        with open(args.save_prompt, 'w', encoding='utf-8') as f:
            f.write(prompt)
        print(f"✓ Prompt saved to: {args.save_prompt}")
        print()

    # Process based on API choice
    if args.api == 'manual':
        print("MANUAL MODE")
        print("-" * 70)
        print("The complete prompt has been generated.")
        print()
        print("To generate the invoice manually:")
        print("1. Copy the prompt below (or use --save-prompt to save to file)")
        print("2. Paste into Claude, ChatGPT, or your preferred LLM")
        print("3. The LLM will generate the Excel invoice")
        print()
        print("=" * 70)
        print("PROMPT START")
        print("=" * 70)
        print(prompt)
        print("=" * 70)
        print("PROMPT END")
        print("=" * 70)

    elif args.api == 'claude':
        # Get API key
        api_key = args.api_key or os.environ.get('ANTHROPIC_API_KEY')
        if not api_key:
            print("ERROR: Claude API key required")
            print("Provide via --api-key or ANTHROPIC_API_KEY environment variable")
            sys.exit(1)

        # Call Claude
        model = args.model or "claude-3-5-sonnet-20241022"
        response = call_claude_api(prompt, api_key, model)

        print("\n" + "=" * 70)
        print("LLM RESPONSE")
        print("=" * 70)
        print(response)
        print("=" * 70)

        # Note: Actual Excel generation would require additional processing
        # The LLM response would need to be parsed and converted to Excel
        print("\nNOTE: Excel file generation requires additional processing.")
        print("The LLM has provided instructions/code for creating the invoice.")

    elif args.api == 'openai':
        # Get API key
        api_key = args.api_key or os.environ.get('OPENAI_API_KEY')
        if not api_key:
            print("ERROR: OpenAI API key required")
            print("Provide via --api-key or OPENAI_API_KEY environment variable")
            sys.exit(1)

        # Call OpenAI
        model = args.model or "gpt-4"
        response = call_openai_api(prompt, api_key, model)

        print("\n" + "=" * 70)
        print("LLM RESPONSE")
        print("=" * 70)
        print(response)
        print("=" * 70)

        print("\nNOTE: Excel file generation requires additional processing.")
        print("The LLM has provided instructions/code for creating the invoice.")

    print("\n" + "=" * 70)
    print("NEXT STEPS")
    print("=" * 70)
    print("1. Review the LLM output for accuracy")
    print("2. If using manual mode, paste the prompt into your preferred LLM")
    print("3. Generate the Excel file following the LLM's guidance")
    print("4. Validate all calculations before sending to client")
    print()


if __name__ == "__main__":
    main()
