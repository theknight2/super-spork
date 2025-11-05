# SUI Rich List Scraper

This repository contains scripts to scrape the SUI cryptocurrency rich list from coincarp.com.

## Important Note

The target website (coincarp.com) uses bot protection (likely Cloudflare), which makes scraping challenging. The scripts provided here are designed to work on your local machine with proper browser automation tools.

## Files

- `scrape_sui_richlist.py` - Simple version using requests (may be blocked)
- `scrape_sui_richlist_playwright.py` - Advanced version using Playwright (recommended)
- `requirements.txt` - Python dependencies

## Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

### Setup

1. Clone this repository or download the files

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. **For Playwright version** (recommended), install browser binaries:
```bash
playwright install chromium
```

If you encounter issues, try:
```bash
playwright install chromium --with-deps
```

## Usage

### Method 1: Playwright Version (Recommended)

This method is more reliable for bypassing bot protection:

```bash
python3 scrape_sui_richlist_playwright.py
```

### Method 2: Simple Requests Version

This may be blocked by the website's bot protection:

```bash
python3 scrape_sui_richlist.py
```

## Output Files

The scripts will generate the following files:

1. **sui_richlist.json** - Complete data in JSON format with rank, address, balance, and percentage
2. **sui_addresses.txt** - Plain text file with one address per line
3. **sui_richlist.csv** - CSV format (Playwright version only)

### Example JSON Output

```json
[
  {
    "rank": "1",
    "address": "0x5b45da03d42b64f...",
    "balance": "1,234,567,890 SUI",
    "percentage": "5.23%"
  },
  ...
]
```

## Troubleshooting

### 403 Forbidden Error

If you get a 403 error, the website is blocking automated requests. Try:

1. Using the Playwright version instead of the requests version
2. Adding delays between requests
3. Using a VPN or different network
4. Running the script from a residential IP address

### Playwright Browser Not Found

If Playwright can't find the browser:

```bash
playwright install chromium
```

### Screenshot and Debug Files

When the scraper encounters issues, it saves debug files:

- `page_screenshot.png` - Screenshot of the page (Playwright version)
- `page_debug.html` - Raw HTML content
- `response_debug.html` - Response content (requests version)

Check these files to understand what went wrong.

## Alternative: Manual Method

If automated scraping doesn't work due to aggressive bot protection, you can:

1. Open the website in your browser
2. Open Developer Tools (F12)
3. Go to the Network tab
4. Refresh the page
5. Look for API calls that return JSON data with the rich list
6. Use those API endpoints directly

Look for XHR/Fetch requests that might contain the data in a more accessible format.

## Limitations

- The website may limit the number of entries shown per page
- Pagination may need to be implemented for complete data
- Bot protection may block requests from cloud/data center IPs
- The website structure may change over time, requiring script updates

## Legal and Ethical Considerations

- Respect the website's robots.txt file
- Don't overwhelm the server with too many requests
- Use appropriate delays between requests
- Ensure your use case complies with the website's terms of service
- This tool is for educational purposes

## License

This project is provided as-is for educational purposes.
