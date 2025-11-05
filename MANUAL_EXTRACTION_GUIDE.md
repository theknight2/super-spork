# Manual Data Extraction Guide

Since the website has strong Cloudflare protection, here's how to manually extract the SUI rich list data:

## Method 1: Browser DevTools Console (Easiest)

1. Open https://www.coincarp.com/currencies/sui/richlist/ in your browser
2. Wait for the page to fully load
3. Press `F12` to open Developer Tools
4. Go to the **Console** tab
5. Paste this JavaScript code:

```javascript
// Extract rich list data from the page
const richlist = [];
const rows = document.querySelectorAll('tbody tr');

rows.forEach((row, index) => {
    const cells = row.querySelectorAll('td');
    if (cells.length >= 4) {
        richlist.push({
            rank: cells[0].innerText.trim(),
            address: cells[1].innerText.trim(),
            balance: cells[2].innerText.trim(),
            percentage: cells[3].innerText.trim()
        });
    }
});

// Display results
console.log(`Found ${richlist.length} addresses`);
console.table(richlist);

// Download as JSON
const dataStr = JSON.stringify(richlist, null, 2);
const dataBlob = new Blob([dataStr], {type: 'application/json'});
const url = URL.createObjectURL(dataBlob);
const link = document.createElement('a');
link.href = url;
link.download = 'sui_richlist.json';
link.click();

// Also download addresses only
const addresses = richlist.map(entry => entry.address).join('\n');
const addrBlob = new Blob([addresses], {type: 'text/plain'});
const addrUrl = URL.createObjectURL(addrBlob);
const addrLink = document.createElement('a');
addrLink.href = addrUrl;
addrLink.download = 'sui_addresses.txt';
addrLink.click();

console.log('Files downloaded!');
```

6. Press Enter - the files will automatically download!

## Method 2: Copy Table Directly

1. Open the rich list page in your browser
2. Right-click on the table
3. Click "Inspect" or "Inspect Element"
4. In the Elements/Inspector tab, find the `<table>` or `<tbody>` element
5. Right-click on it → Copy → Copy Element
6. Paste into a text editor
7. Use a tool like https://www.convertcsv.com/html-table-to-csv.htm to convert to CSV

## Method 3: Network Tab (Find API)

1. Open the page with DevTools already open (F12 before loading)
2. Go to the **Network** tab
3. Filter by **XHR** or **Fetch**
4. Reload the page
5. Look for requests that might contain the rich list data (usually JSON format)
6. Click on promising requests and check the **Response** tab
7. If you find the right endpoint, copy the request as cURL or directly use the JSON

Common API patterns to look for:
- `/api/richlist`
- `/currencies/sui/data`
- `/v1/sui/holders`
- Requests returning JSON with address data

## Method 4: Browser Extension

Use a scraping extension like:
- **Web Scraper** (Chrome/Edge)
- **Data Miner** (Chrome/Edge)
- **Instant Data Scraper** (Chrome/Edge)

These can extract table data automatically.

## Method 5: Python Script on Your Local Machine

The Playwright script we created **will work on your local machine**:

```bash
# Install dependencies
pip install playwright beautifulsoup4 lxml

# Install browser
playwright install chromium

# Run the scraper
python3 scrape_sui_richlist_playwright.py
```

This bypasses Cloudflare by using a real browser.

## Method 6: Scraping Services

If you need automated scraping, use a service that handles bot protection:

- **ScraperAPI** - https://www.scraperapi.com/
- **Bright Data** - https://brightdata.com/
- **Apify** - https://apify.com/
- **Octoparse** - https://www.octoparse.com/

These services have infrastructure to bypass Cloudflare and similar protections.

## Quick JavaScript Bookmarklet

Create a bookmarklet for one-click extraction:

1. Create a new bookmark
2. Set the URL to:

```javascript
javascript:(function(){const r=[];document.querySelectorAll('tbody tr').forEach(row=>{const c=row.querySelectorAll('td');if(c.length>=4)r.push({rank:c[0].innerText.trim(),address:c[1].innerText.trim(),balance:c[2].innerText.trim(),percentage:c[3].innerText.trim()})});const d=JSON.stringify(r,null,2);const b=new Blob([d],{type:'application/json'});const u=URL.createObjectURL(b);const l=document.createElement('a');l.href=u;l.download='sui_richlist.json';l.click();alert('Downloaded '+r.length+' addresses')})();
```

3. Click the bookmark when on the rich list page to instantly download the data

## Why This Happens

The website uses **Cloudflare Bot Management** which:
- Detects automated tools (requests, curl, etc.)
- Blocks data center IPs
- Requires JavaScript execution and browser fingerprinting
- May use CAPTCHA challenges

This is why browser-based methods work but scripts fail.
