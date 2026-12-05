# Proposal: Database cleaning (purchase prices) and API integration

**Find the job on Upwork:** search "Database Cleaning and API Integration" (purchase prices, MySQL).

---

Hi, messy price data is something I fix often, so I built a working cleaner first. clean_prices.py, a deliberately messy sample, and the cleaned output are attached.

**What it handles:**
- The same supplier written five ways ("ACME SUPPLY INC.", "Acme Supply", "acme supply llc") becomes one name.
- Mixed SKU formats (ab-100, AB 100, AB100) become one SKU.
- Prices in any format: "$1.25", "1.299,00 EUR", "USD 13.50". Every price is converted to one currency.
- Pack prices turned into unit prices ("box/12" at $14.40 becomes $1.20 each) so they're comparable.
- Mixed date formats, and duplicate rows removed.
- Outliers flagged: in the sample, a $135 price on a part that normally costs about $14 is caught as a likely data-entry error.
- Rows that can't be read are listed on an Issues tab instead of being silently dropped.
- Outputs a clean CSV, an Excel report, and a ready-to-run SQL file to load back into MySQL.

**For your project:** I'll run it directly against your MySQL database (a copy first), add your own supplier and unit rules, and connect the API you mentioned so new prices arrive clean, for example live currency rates or your supplier or ERP feed.

**Suggested rate:** $30/hr. I can give a fixed price after a 15-minute look at a sample export.
