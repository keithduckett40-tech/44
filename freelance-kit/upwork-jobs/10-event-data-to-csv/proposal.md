# Proposal: Pull event data from various sources into CSV files

**Find the job on Upwork:** search "event data CSV" (data entry, fixed price).

---

Hi, rather than copy events by hand, I built a small tool that does it accurately, and it's ready to use now. events_to_csv.py and a sample CSV are attached.

- Reads the structured event data most event sites already publish, plus page markup as a fallback.
- One clean row per event: name, start and end in ISO format with the time zone, venue, full address, price range, currency, organizer, URL and status.
- Removes the same event listed on two sites, and sorts by date.
- Works on a list of URLs or on saved pages, with a polite delay between requests.

Tested on sample pages: it pulled 3 events, merged a duplicate listing, and filled in every field the source had.

Send me the sources and the exact columns or format you need, and I'll deliver the CSV, plus the tool if you want to rerun it yourself.

**Suggested bid:** match your budget, delivered in 24 hours
