#!/usr/bin/env python3
"""
Try to scrape SUI Rich List by inspecting potential API endpoints
"""

import requests
import json

def try_api_endpoints():
    """Try various potential API endpoints that might return the rich list data"""

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json, text/javascript, */*; q=0.01',
        'Accept-Language': 'en-US,en;q=0.5',
        'Referer': 'https://www.coincarp.com/currencies/sui/richlist/',
        'X-Requested-With': 'XMLHttpRequest',
    }

    # Possible API endpoints to try
    api_urls = [
        'https://www.coincarp.com/api/currencies/sui/richlist/',
        'https://api.coincarp.com/currencies/sui/richlist/',
        'https://www.coincarp.com/currencies/sui/richlist/data',
        'https://www.coincarp.com/api/v1/sui/richlist',
        'https://www.coincarp.com/chart-data/sui-richlist',
    ]

    for url in api_urls:
        try:
            print(f"\nTrying: {url}")
            response = requests.get(url, headers=headers, timeout=10)
            print(f"Status: {response.status_code}")

            if response.status_code == 200:
                print(f"Success! Content preview:")
                print(response.text[:500])

                # Try to parse as JSON
                try:
                    data = response.json()
                    print("Valid JSON response!")
                    with open(f"api_response_{api_urls.index(url)}.json", 'w') as f:
                        json.dump(data, f, indent=2)
                    return data
                except:
                    print("Not JSON format")
                    with open(f"api_response_{api_urls.index(url)}.html", 'w') as f:
                        f.write(response.text)
            else:
                print(f"Failed with status {response.status_code}")

        except Exception as e:
            print(f"Error: {e}")

    return None

if __name__ == "__main__":
    print("Attempting to find API endpoints for SUI Rich List...")
    print("=" * 60)

    result = try_api_endpoints()

    if result:
        print("\n" + "=" * 60)
        print("Found working endpoint!")
    else:
        print("\n" + "=" * 60)
        print("No working API endpoint found.")
        print("The data is likely loaded via JavaScript on the page.")
