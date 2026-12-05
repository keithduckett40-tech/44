# Proposal: Custom script writer for a construction estimating spreadsheet

**Find the job on Upwork:** search "Custom Script Writer for Google Sheets" (construction estimating).

---

Hi, I build estimating tools, and I put together a working example so you can judge the quality before we talk. construction-estimate.xlsx and Estimate.gs are attached.

**The workbook:**
- **Cost DB:** your items with unit, material cost and labor hours per unit.
- **Estimate:** pick an item code from a dropdown and type the quantity. It pulls the price and labor automatically, then adds waste, sales tax on materials, labor at your rate, overhead and profit.
- **Quote:** a clean client-facing page that shows scope and total price but never your internal costs.

**The script (Estimating menu in Google Sheets):**
- One click emails the Quote tab as a PDF to the client, or saves it to a "Quotes" folder in Drive.
- "Check estimate" flags codes missing from the cost database and empty quantities.
- "Duplicate as revision" saves R2, R3 and so on, so you never lose an older bid.
- "New estimate" clears the job and keeps your prices.

The math is tested: on the sample garage job, materials with waste came to $15,192, labor $15,370, and the bid with overhead and profit $39,197. Every line checks by hand.

For your sheet, I'll write the scripts against your existing layout rather than make you switch. Tell me the 3 things that slow you down most, such as takeoffs, supplier price updates, change orders or proposal PDFs, and I'll start there.

**Suggested rate:** $30/hr, or a fixed price once I've seen the sheet
