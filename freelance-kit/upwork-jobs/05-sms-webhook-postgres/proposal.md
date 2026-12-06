# Proposal: Python backend for text-message webhooks + PostgreSQL ($250 fixed)

**Job link:** https://www.upwork.com/jobs/~022065926021429101855 (Python + Django required, $250 fixed). Sample is Flask; offer to deliver it as a Django app.

---

Hi, I built a working version before writing this, so you can run it right now. app.py and its tests are attached.

**What it does:**
- Receives inbound texts on `/sms`. It works with Twilio's webhook out of the box and with any provider that posts JSON (Telnyx, Plivo, your own).
- Looks up the texter in PostgreSQL and replies. The demo answers "STATUS 1042" with that order's status and ETA, but only if the order belongs to the texting phone number, so nobody can look up someone else's order.
- Handles STOP/START opt-outs, stores them, and never replies to an opted-out number.
- Logs every message and reply for your staff.
- Verifies Twilio's signature so fake requests are rejected. Has a `/health` endpoint for monitoring.

I tested it against a real PostgreSQL database: status lookups, refusing other people's orders, opt-out and opt-in, and logging all pass.

Send me your table names and what texters should be able to ask, and I'll swap the demo queries for yours. I can also deploy it (Render, Railway, Fly or your server) and point your number at it.

**Suggested bid:** $200 fixed, delivered in 2–3 days
