// Creates a demo Jira project setup for Shipnote: one released and one upcoming version with a mix of issues.
// Usage: JIRA_SITE=https://you.atlassian.net JIRA_EMAIL=you@x.com JIRA_TOKEN=... PROJECT=SHIP node scripts/seed-demo.mjs
const { JIRA_SITE, JIRA_EMAIL, JIRA_TOKEN, PROJECT = 'SHIP' } = process.env;
if (!JIRA_SITE || !JIRA_EMAIL || !JIRA_TOKEN) {
  console.error('Set JIRA_SITE, JIRA_EMAIL and JIRA_TOKEN.');
  process.exit(1);
}
const auth = 'Basic ' + Buffer.from(`${JIRA_EMAIL}:${JIRA_TOKEN}`).toString('base64');
async function j(method, path, body) {
  const res = await fetch(JIRA_SITE.replace(/\/$/, '') + path, {
    method,
    headers: { Authorization: auth, Accept: 'application/json', 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await res.text();
  if (!res.ok) throw new Error(`${method} ${path} ${res.status}: ${text}`);
  return text ? JSON.parse(text) : null;
}

const project = await j('GET', `/rest/api/3/project/${PROJECT}`);
const types = Object.fromEntries((project.issueTypes || []).map((t) => [t.name.toLowerCase(), t.id]));
const typeId = (n) => types[n] || types.task || Object.values(types)[0];

const day = (d) => new Date(Date.now() + d * 86400000).toISOString().slice(0, 10);
const mkVersion = (name, releaseDate, released = false) =>
  j('POST', '/rest/api/3/version', { name, projectId: Number(project.id), releaseDate, released });

const v1 = await mkVersion('2.3.0', day(-14), true);
const v2 = await mkVersion('2.4.0', day(3));

const issues = [
  [v2, 'story', 'Add dark mode to the dashboard', 'Done', 'Medium'],
  [v2, 'story', 'Export reports as CSV', 'Done', 'Medium'],
  [v2, 'story', 'Bulk-edit tags on invoices', 'In Progress', 'Medium'],
  [v2, 'bug', 'Payment fails when card is retried after a timeout', 'In Progress', 'Highest'],
  [v2, 'bug', '[iOS] App crashes when opening settings offline', 'Done', 'High'],
  [v2, 'bug', 'Search ignores accents in customer names', 'Done', 'Low'],
  [v2, 'task', 'Upgrade build pipeline to Node 22', 'Done', 'Low', ['internal']],
  [v2, 'task', 'Add audit log for admin role changes', 'To Do', 'High'],
  [v1, 'story', 'Two-factor sign-in with authenticator apps', 'Done', 'High'],
  [v1, 'bug', 'Invoice totals rounded wrong for JPY', 'Done', 'Medium'],
];

for (const [v, type, summary, status, priority, labels = []] of issues) {
  const created = await j('POST', '/rest/api/3/issue', {
    fields: {
      project: { id: project.id },
      issuetype: { id: typeId(type) },
      summary,
      fixVersions: [{ id: v.id }],
      labels,
      ...(priority ? { priority: { name: priority } } : {}),
    },
  }).catch(async (e) => {
    // Team-managed projects may not allow priority; retry without it.
    if (!String(e.message).includes('priority')) throw e;
    return j('POST', '/rest/api/3/issue', {
      fields: { project: { id: project.id }, issuetype: { id: typeId(type) }, summary, fixVersions: [{ id: v.id }], labels },
    });
  });
  if (status !== 'To Do') {
    const { transitions } = await j('GET', `/rest/api/3/issue/${created.key}/transitions`);
    const t = transitions.find((x) => x.to?.name?.toLowerCase() === status.toLowerCase() || x.name.toLowerCase() === status.toLowerCase());
    if (t) await j('POST', `/rest/api/3/issue/${created.key}/transitions`, { transition: { id: t.id } });
  }
  console.log(created.key, status, summary);
}
console.log('Done. Open the project, then Apps > Shipnote.');
