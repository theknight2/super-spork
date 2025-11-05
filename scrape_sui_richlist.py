#!/usr/bin/env python3
"""
Scrape SUI Rich List from coincarp.com
"""

import json
import requests
from bs4 import BeautifulSoup

def scrape_sui_richlist():
    """Scrape the SUI rich list and return all addresses with their data"""

    url = "https://www.coincarp.com/currencies/sui/richlist/"

    # Headers to mimic a real browser
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Cache-Control': 'max-age=0',
    }

    richlist = []

    try:
        print(f"Fetching URL: {url}")
        response = requests.get(url, headers=headers, timeout=30)

        print(f"Status Code: {response.status_code}")

        if response.status_code == 403:
            print("Got 403 Forbidden - the site is blocking automated requests")
            print("Saving the response for debugging...")
            with open("response_debug.html", "w") as f:
                f.write(response.text)
            return []

        response.raise_for_status()

        # Parse HTML
        soup = BeautifulSoup(response.content, 'lxml')

        # Find the table - looking for different possible selectors
        table = soup.find('table')

        if not table:
            print("Table not found. Trying to find tbody...")
            tbody = soup.find('tbody')
        else:
            tbody = table.find('tbody')

        if not tbody:
            print("Could not find table body. Saving HTML for inspection...")
            with open("response_debug.html", "w", encoding="utf-8") as f:
                f.write(response.text)
            print("HTML saved to response_debug.html")
            return []

        # Find all rows
        rows = tbody.find_all('tr')
        print(f"Found {len(rows)} rows")

        for idx, row in enumerate(rows):
            try:
                # Extract data from each column
                columns = row.find_all('td')

                if len(columns) >= 4:
                    rank = columns[0].get_text(strip=True)
                    address = columns[1].get_text(strip=True)
                    balance = columns[2].get_text(strip=True)
                    percentage = columns[3].get_text(strip=True)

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

        print(f"\nTotal addresses scraped: {len(richlist)}")

    except requests.exceptions.RequestException as e:
        print(f"Request error: {e}")
    except Exception as e:
        print(f"Error during scraping: {e}")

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

if __name__ == "__main__":
    print("Starting SUI Rich List scraper...")
    print("=" * 60)

    richlist = scrape_sui_richlist()

    if richlist:
        save_results(richlist)
        save_addresses_only(richlist)

        print("\n" + "=" * 60)
        print("Summary:")
        print(f"Total addresses scraped: {len(richlist)}")
        print("\nFirst 5 entries:")
        for entry in richlist[:5]:
            print(f"  Rank {entry['rank']}: {entry['address']} - {entry['balance']} ({entry['percentage']})")
    else:
        print("\nNo data was scraped. The website might be using JavaScript to load the data.")
        print("Check response_debug.html if it was created.")
