# Proposal: Workflow automation to check a website at a regular interval

**Find the job on Upwork:** search "Workflow Automation for Website Check" (Python category, hourly).

---

Hi, I've already written the monitor so you can try it today. monitor.py and an example config are attached.

What it does:
- Checks the page every 60 seconds (configurable), with random jitter so it behaves like a person and doesn't hammer the site.
- Watches only the part you care about (a CSS selector or a regex), so ads and timestamps don't cause false alerts.
- Alerts you instantly by Telegram, email, or a Slack/Discord webhook, with a before/after diff.
- Optional rules: alert only when "No appointments available" disappears, or only when certain text appears.
- Backs off on errors and on HTTP 429 (rate limiting), and remembers its state between restarts.
- Runs non-stop, or once per run from cron / Windows Task Scheduler.

Tested locally: the page changed from "No appointments available" to "Appointments available: Dec 12" and it fired an alert with the diff on the next check.

For the VFS site specifically: some pages load their slots with JavaScript or sit behind a login. If yours does, I'll switch the fetch step to a headless browser (Playwright), which keeps everything else the same. I won't build anything that gets around CAPTCHAs or the site's protections.

Send me the exact page and what should trigger the alert, and I'll configure and hand it over ready to run.

**Suggested rate:** $25/hr, est. 2–4 hours
