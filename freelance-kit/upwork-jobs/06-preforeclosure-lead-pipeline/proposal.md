# Proposal: Automation developer for preforeclosure leads (Illinois, $150 fixed)

**Find the job on Upwork:** search "Automation Developer for Preforeclosure Leads".

---

Hi, I built the core of this already so you can see it work on real-looking Illinois data. pipeline.py, sample inputs and the output are attached.

**What it does each time you run it:**
1. Reads every county export you drop in a folder, CSV or Excel. Column names don't need to match: "Defendant", "Owner Name" and "Grantor" all map to Owner.
2. Cleans the data: splits "SMITH, JOHN A" into first and last name, flags LLCs and trusts, standardizes addresses ("123 North Oak Street" becomes "123 N OAK ST"), and fixes ZIP codes, dates and dollar amounts.
3. Removes duplicates by case number and by property address, keeping the newest filing. In the demo, 5 rows from two counties became 4 unique leads.
4. Flags absentee owners (mailing address differs from the property) and estimates equity.
5. Scores every lead 0–100 so the hottest ones are at the top.
6. Remembers past runs, so each new batch shows only the NEW leads first.
7. Outputs a CRM-ready CSV and an Excel report with a summary tab.

Next steps I can add: pulling filings automatically from the county portals you use (where their terms allow), pushing straight into your CRM (Podio, REsimpli, GoHighLevel, a Google Sheet), and a skip-tracing export format. I can also run it on a daily schedule.

**Suggested bid:** $150 fixed, 3 days
