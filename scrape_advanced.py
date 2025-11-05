#!/usr/bin/env python3
"""
Advanced scraping attempt with session management and cookie handling
"""

import requests
from bs4 import BeautifulSoup
import json
import time

def scrape_with_session():
    """Try scraping with a persistent session"""

    session = requests.Session()

    # More complete browser headers
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'Cache-Control': 'max-age=0',
    }

    session.headers.update(headers)

    url = "https://www.coincarp.com/currencies/sui/richlist/"

    try:
        print("Step 1: Visiting main site to establish session...")
        # First visit the main page
        main_response = session.get("https://www.coincarp.com/", timeout=10)
        print(f"Main page status: {main_response.status_code}")
        time.sleep(2)

        print("\nStep 2: Visiting rich list page...")
        response = session.get(url, timeout=10)
        print(f"Rich list page status: {response.status_code}")

        if response.status_code == 403:
            print("\nCloudflare or similar protection detected.")
            print("Response headers:")
            for key, value in response.headers.items():
                print(f"  {key}: {value}")

            # Check if it's Cloudflare
            if 'cloudflare' in response.text.lower() or 'cf-ray' in response.headers:
                print("\nCloudflare protection confirmed.")
                print("This requires:")
                print("  1. Browser automation (Playwright/Selenium) on your local machine")
                print("  2. Or using a service like ScraperAPI, Bright Data, etc.")
                print("  3. Or manually extracting data from browser DevTools")

            return None

        if response.status_code == 200:
            print("Success! Parsing page...")

            soup = BeautifulSoup(response.content, 'html.parser')

            # Save for inspection
            with open("page_source.html", "w", encoding="utf-8") as f:
                f.write(response.text)
            print("Page source saved to page_source.html")

            # Try to find table
            table = soup.find('table')
            if table:
                rows = table.find_all('tr')
                print(f"Found {len(rows)} rows in table")

                richlist = []
                for row in rows[1:]:  # Skip header
                    cols = row.find_all('td')
                    if len(cols) >= 4:
                        richlist.append({
                            'rank': cols[0].get_text(strip=True),
                            'address': cols[1].get_text(strip=True),
                            'balance': cols[2].get_text(strip=True),
                            'percentage': cols[3].get_text(strip=True),
                        })

                if richlist:
                    with open('sui_richlist.json', 'w') as f:
                        json.dump(richlist, f, indent=2)
                    print(f"\nScraped {len(richlist)} addresses!")
                    return richlist
            else:
                print("No table found - data might be loaded via JavaScript")

    except Exception as e:
        print(f"Error: {e}")

    return None

if __name__ == "__main__":
    print("Advanced Scraping Attempt")
    print("=" * 60)

    result = scrape_with_session()

    if result:
        print("\nSuccess! First 5 entries:")
        for entry in result[:5]:
            print(f"  {entry['rank']}: {entry['address']}")
    else:
        print("\nFailed to scrape data.")
        print("\nRECOMMENDATION:")
        print("Run the Playwright script on your LOCAL machine:")
        print("  1. pip install playwright")
        print("  2. playwright install chromium")
        print("  3. python3 scrape_sui_richlist_playwright.py")
