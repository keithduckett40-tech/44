# Website Contact Extractor

Give it a list of business websites. For each one it visits the homepage and the pages most likely to hold contact details (contact, about, team, support, locations) and returns one row per website with:

- public email addresses (mailto links and visible text, junk like image names filtered out)
- phone numbers (tel: links and visible text)
- social profile links: LinkedIn, Facebook, Instagram, X/Twitter, YouTube, TikTok (share buttons filtered out)

It respects robots.txt by default and only reads pages the site already publishes. No logins, no cookies, no personal-profile scraping.

**Input:** `startUrls` (list of websites), `maxPagesPerDomain` (default 6), `respectRobotsTxt` (default true).

**Output:** one dataset row per website: `domain, emails, phones, linkedin, facebook, instagram, x, youtube, tiktok, pagesVisited, error`. Export as CSV, Excel or JSON.

Use it to build B2B lead lists, enrich a CRM with company contact info, or check your own sites. You are responsible for using the contact data in line with anti-spam and privacy laws (CAN-SPAM, GDPR) where you operate.
