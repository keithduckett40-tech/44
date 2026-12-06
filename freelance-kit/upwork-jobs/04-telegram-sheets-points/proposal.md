# Proposal: TG Bot + Google Sheets Points Tracking System ($500 fixed)

**Job link:** https://www.upwork.com/jobs/~022065529988840792206 (search "TG Bot Google Sheets Points Tracking")

---

Hi, I've already built a working version so you can see exactly what you'd get. Code.gs is attached.

It runs entirely inside your Google Sheet (Apps Script), so there's no server to pay for or maintain.

**In your Telegram group:**
- `/add @user 10 reason` and `/remove @user 5 reason`: admins only
- `/points` or `/points @user`: check a balance
- `/top`: top-10 leaderboard
- `/history`: a member's last 10 changes

**In the Sheet:** a Balances tab, a full audit Log (who gave what to whom, when, and why), and a Settings tab where you list your admins. It locks while writing, so two admins adding points at once can't corrupt a balance.

I've tested it: admins add and remove points, non-admins get refused, and the balances, leaderboard and history all come out right.

To finish it for you: I'd connect it to your bot and add any rules you need, such as daily limits, point categories, rewards to redeem, or weekly resets. Setup takes about 5 minutes and I'll walk you through it or do it on a call.

**Suggested bid:** $350 fixed (under the $500 budget), delivered in 2 days
