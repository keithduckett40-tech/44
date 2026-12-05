# Shipnote

Know if your Jira release is ready, and ship the release notes in one click.

Shipnote is a Forge app for Jira and Confluence with a Rovo agent.

- **Project page (Jira > project > Apps > Shipnote):** pick a version and see a readiness score, a verdict (Ready to ship, On track, At risk), open high-priority issues, unassigned work and days to the release date. Below it, a release-notes draft built from the done issues, grouped into New features, Bug fixes and Maintenance. Edit it and publish it to a Confluence space.
- **Rovo agent "Shipnote":** ask "Is our next release ready to ship?" or "Write customer-facing release notes for 2.4.0". The agent reads the live version data through Forge actions, rewrites the notes in plain language, and publishes them to Confluence when you say so.

Issues labelled `internal`, `no-release-notes` or `skip-release-notes` are left out of the notes.

## Install (judges)

Use the installation link on the Devpost page, choose your Atlassian site, and approve. Then:

1. In a Jira project, create a version under Releases and set Fix version on a few issues. Or run the seed script below to create a demo project setup.
2. Open the project, then **Apps > Shipnote** in the sidebar.
3. For the agent, open Rovo chat, choose **Shipnote** under agents, and use a conversation starter. Tell it the project key, for example `SHIP`.

### Demo data

```
JIRA_SITE=https://your-site.atlassian.net JIRA_EMAIL=you@example.com JIRA_TOKEN=<api token> PROJECT=SHIP node scripts/seed-demo.mjs
```

This creates version 2.3.0 (released) and 2.4.0 (due in 3 days) with features, bugs, an open Highest-priority bug, and an internal task.

## Develop

```
npm install
npm test            # unit tests for the readiness and notes logic
forge deploy
forge install --site your-site.atlassian.net --product jira
forge install --site your-site.atlassian.net --product confluence
```

Run `forge register` once first to give the app its own ID.

## How it works

- `src/lib/notes.js` is pure logic: readiness scoring, risk detection, grouping issues into notes, and Markdown to Confluence storage conversion. It is fully unit tested.
- `src/lib/atlassian.js` calls Jira REST v3 (`project/{key}/versions`, `search/jql` with paging) and Confluence REST v2 (`spaces`, `pages`) as the signed-in user, so people only see what they already have access to.
- `src/index.js` exposes the UI resolver and three Rovo actions: `list-versions`, `get-release-report` (GET) and `publish-release-notes` (CREATE).
- `src/frontend/index.jsx` is the UI Kit project page.
