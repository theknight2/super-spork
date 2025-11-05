#!/usr/bin/env python3
"""
Scrape SUI Rich List from coincarp.com using Playwright
This version uses Playwright which is better at handling bot protection
"""

import json
import time
from playwright.sync_api import sync_playwright

def scrape_sui_richlist():
    """Scrape the SUI rich list and return all addresses with their data"""

    url = "https://www.coincarp.com/currencies/sui/richlist/"
    richlist = []

    with sync_playwright() as p:
        print("Launching browser...")
        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            viewport={'width': 1920, 'height': 1080}
        )

        page = context.new_page()

        try:
            print(f"Navigating to: {url}")
            page.goto(url, wait_until='networkidle', timeout=60000)

            # Wait a bit for any JavaScript to execute
            print("Waiting for page to fully load...")
            time.sleep(5)

            # Take a screenshot for debugging
            page.screenshot(path="page_screenshot.png")
            print("Screenshot saved as page_screenshot.png")

            # Try to find the table
            print("Looking for table rows...")

            # Wait for table rows to be visible
            page.wait_for_selector('tbody tr', timeout=30000)

            # Extract data from table rows
            rows = page.query_selector_all('tbody tr')
            print(f"Found {len(rows)} rows")

            for idx, row in enumerate(rows):
                try:
                    cells = row.query_selector_all('td')

                    if len(cells) >= 4:
                        rank = cells[0].inner_text().strip()
                        address = cells[1].inner_text().strip()
                        balance = cells[2].inner_text().strip()
                        percentage = cells[3].inner_text().strip()

                        entry = {
                            "rank": rank,
                            "address": address,
                            "balance": balance,
                            "percentage": percentage
                        }

                        richlist.append(entry)
                        print(f"Scraped: Rank {rank} - {address}")

                except Exception as e:
                    print(f"Error parsing row {idx}: {e}")
                    continue

            # Check if we need to handle pagination
            print("\nChecking for pagination...")
            next_button = page.query_selector('a[rel="next"], button:has-text("Next"), .pagination .next')

            if next_button and len(richlist) > 0:
                print("Note: Pagination found but only scraping first page. Modify script to handle multiple pages.")

            print(f"\nTotal addresses scraped: {len(richlist)}")

        except Exception as e:
            print(f"Error during scraping: {e}")
            # Save page content for debugging
            with open("page_debug.html", "w", encoding="utf-8") as f:
                f.write(page.content())
            print("Page HTML saved to page_debug.html")

        finally:
            browser.close()

    return richlist

def save_results(richlist, filename="sui_richlist.json"):
    """Save the rich list to a JSON file"""
    with open(filename, 'w') as f:
        json.dump(richlist, indent=2, fp=f)
    print(f"\nResults saved to {filename}")

def save_addresses_only(richlist, filename="sui_addresses.txt"):
    """Save only the addresses to a text file"""
    with open(filename, 'w') as f:
        for entry in richlist:
            f.write(f"{entry['address']}\n")
    print(f"Addresses saved to {filename}")

def save_csv(richlist, filename="sui_richlist.csv"):
    """Save the rich list to a CSV file"""
    import csv
    with open(filename, 'w', newline='') as f:
        if richlist:
            writer = csv.DictWriter(f, fieldnames=richlist[0].keys())
            writer.writeheader()
            writer.writerows(richlist)
    print(f"CSV saved to {filename}")

if __name__ == "__main__":
    print("Starting SUI Rich List scraper (Playwright version)...")
    print("=" * 60)

    richlist = scrape_sui_richlist()

    if richlist:
        save_results(richlist)
        save_addresses_only(richlist)
        save_csv(richlist)

        print("\n" + "=" * 60)
        print("Summary:")
        print(f"Total addresses scraped: {len(richlist)}")
        print("\nFirst 5 entries:")
        for entry in richlist[:5]:
            print(f"  Rank {entry['rank']}: {entry['address']} - {entry['balance']} ({entry['percentage']})")

        if len(richlist) >= 3:
            print("\nLast 3 entries:")
            for entry in richlist[-3:]:
                print(f"  Rank {entry['rank']}: {entry['address']} - {entry['balance']} ({entry['percentage']})")
    else:
        print("\nNo data was scraped. Check page_screenshot.png and page_debug.html for debugging.")
