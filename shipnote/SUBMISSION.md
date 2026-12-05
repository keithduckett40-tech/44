# Devpost submission: Codegeist 2026

**Project name:** Shipnote
**Tagline:** Know if your Jira release is ready, and ship the release notes in one click.
**Category:** Software teams
**Bonus:** Best Rovo Agent

## Inspiration
Every release ends the same way: someone scrolls the fix-version list, chases the last high-priority bug, then spends an hour turning ticket titles into notes customers can read. The data is already in Jira. We wanted the answer and the notes to be one click away.

## What it does
Shipnote adds a project page to Jira and a Rovo agent.

- Pick a version and get a readiness score out of 100, a verdict (Ready to ship, On track, At risk) and days to the release date.
- See what could hold the release: open high-priority issues, unassigned work, work not started close to the date, a passed release date.
- Get a release-notes draft built from done issues, grouped into New features, Bug fixes and Maintenance, with ticket noise like "[iOS]" prefixes cleaned up. Internal issues are left out by label.
- Edit the draft and publish it as a Confluence page.
- Or ask the Shipnote Rovo agent: "Is our next release ready to ship?", "What's blocking 2.4.0?", "Write customer-facing notes for the next version". It pulls live data through Forge actions, rewrites the notes in plain language, and publishes to Confluence only after you confirm.

## How we built it
Forge with a UI Kit project page, a resolver, and three Rovo actions (list-versions, get-release-report, publish-release-notes). Jira REST v3 for versions and JQL search with paging, Confluence REST v2 to create pages. All calls run as the user, so nobody sees data they can't already see. The scoring and notes logic is a pure module with unit tests.

## Challenges
Making the agent trustworthy: it must never invent issue keys or counts, so the prompt forces it to call the report action first, and the publish action is a CREATE action the agent only runs after the user approves the final text. Converting Markdown to Confluence storage format safely, with escaping.

## Accomplishments
A working readiness check and notes flow with no setup beyond fix versions teams already use.

## What's next
Slack and email digests of the readiness score, notes templates per audience (customers, support, internal), and tracking readiness over time.

## Built with
forge, ui-kit, rovo, jira, confluence, javascript, react

## Links
- Install link: (from the Developer console after deploy)
- Video: (YouTube link)
- Code: https://github.com/keithduckett40-tech/44/tree/claude/project-thread-81goci/shipnote

## Video script (under 3 minutes)
1. (0:00) "Release day. Is 2.4.0 ready?" Open SHIP project, Apps > Shipnote.
2. (0:15) Version 2.4.0: score 50, At risk, due in 3 days. Point at the open Highest bug and the not-started audit-log task.
3. (0:45) Scroll to the notes draft. Internal pipeline task is left out. Edit a line, enter space key, Publish. Open the Confluence page.
4. (1:20) Rovo chat, Shipnote agent: "Is our next release ready to ship? Project SHIP." Agent answers with verdict and blockers.
5. (1:50) "Write customer-facing release notes for it." Agent rewrites. "Publish to space ENG." Agent confirms, publishes, gives link.
6. (2:30) Close: "Shipnote. Know when you're ready, and tell your customers what shipped."
