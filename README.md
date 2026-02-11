# Box Spread Tax & Strategy Calculator

A Streamlit app for calculating the after-tax cost of SPX box spread financing under IRC §1256.

## Features

- **60/40 Tax Treatment**: Automatic split of Section 1256 losses into 60% long-term / 40% short-term capital losses
- **Mark-to-Market Schedule**: Year-by-year deduction schedule with accrued interest and cumulative tax savings
- **Financing Comparison**: Side-by-side comparison against mortgage and margin loan alternatives
- **State Tax Support**: All 50 states + DC with top marginal capital gains rates
- **NIIT Integration**: Net Investment Income Tax included in federal rate calculations

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Push this repo to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your GitHub account
4. Select this repo, branch, and `app.py` as the main file
5. Click **Deploy**

## Tax References

- IRC §1256 (mark-to-market, 60/40 split)
- IRC §1212(c) (§1256 loss carryback)
- IRC §163(d) (investment interest limitation)
- IRC §163(h)(3)(F) (mortgage interest cap)
- Form 6781, Schedule D
