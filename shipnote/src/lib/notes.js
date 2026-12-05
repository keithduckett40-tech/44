// Pure logic for Shipnote: readiness checks and release-notes drafting.
// No Forge imports here so it can be unit tested with plain Node.

const DONE_CATEGORY = 'done';

const SECTION_ORDER = [
  { title: 'New features', match: ['story', 'feature', 'new feature', 'epic', 'improvement'] },
  { title: 'Bug fixes', match: ['bug', 'defect', 'incident'] },
  { title: 'Maintenance', match: ['task', 'sub-task', 'subtask', 'chore', 'tech debt', 'spike'] },
];

const BLOCKING_PRIORITIES = ['highest', 'blocker', 'critical', 'high'];
const INTERNAL_LABELS = ['internal', 'no-release-notes', 'skip-release-notes'];

/** Flatten a Jira search issue into the fields Shipnote uses. */
export function toLite(issue) {
  const f = issue.fields || {};
  return {
    key: issue.key,
    summary: (f.summary || '').trim(),
    type: f.issuetype?.name || 'Task',
    status: f.status?.name || 'Unknown',
    statusCategory: f.status?.statusCategory?.key || 'new',
    priority: f.priority?.name || 'Medium',
    assignee: f.assignee?.displayName || null,
    labels: Array.isArray(f.labels) ? f.labels : [],
  };
}

export function isDone(issue) {
  return issue.statusCategory === DONE_CATEGORY;
}

function isInternal(issue) {
  return issue.labels.some((l) => INTERNAL_LABELS.includes(l.toLowerCase()));
}

export function sectionFor(type) {
  const t = (type || '').toLowerCase();
  for (const s of SECTION_ORDER) if (s.match.includes(t)) return s.title;
  return 'Other changes';
}

/**
 * Readiness report for a version.
 * score: 0-100, share of issues done, minus a penalty per open blocker.
 */
export function readiness(issues, version = {}, today = new Date()) {
  const total = issues.length;
  const done = issues.filter(isDone);
  const open = issues.filter((i) => !isDone(i));
  const blockers = open.filter((i) => BLOCKING_PRIORITIES.includes(i.priority.toLowerCase()));
  const unassigned = open.filter((i) => !i.assignee);
  const inProgress = open.filter((i) => i.statusCategory === 'indeterminate');

  let daysLeft = null;
  if (version.releaseDate) {
    const due = Date.parse(version.releaseDate + 'T00:00:00Z');
    const now = Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate());
    daysLeft = Math.round((due - now) / 86400000);
  }

  const pct = total === 0 ? 0 : Math.round((done.length / total) * 100);
  const score = Math.max(0, Math.min(100, pct - blockers.length * 10));

  const risks = [];
  if (total === 0) risks.push('No issues are assigned to this version yet.');
  if (blockers.length) risks.push(`${blockers.length} high-priority issue${blockers.length > 1 ? 's are' : ' is'} still open.`);
  if (unassigned.length) risks.push(`${unassigned.length} open issue${unassigned.length > 1 ? 's have' : ' has'} no assignee.`);
  if (daysLeft !== null && daysLeft < 0 && open.length) risks.push(`Release date passed ${-daysLeft} day${daysLeft === -1 ? '' : 's'} ago with work still open.`);
  else if (daysLeft !== null && daysLeft <= 3 && open.length > inProgress.length) risks.push(`${open.length - inProgress.length} issue${open.length - inProgress.length > 1 ? 's have' : ' has'} not started and the release is in ${daysLeft} day${daysLeft === 1 ? '' : 's'}.`);

  let verdict = 'On track';
  if (total === 0) verdict = 'Empty';
  else if (open.length === 0) verdict = 'Ready to ship';
  else if (blockers.length || (daysLeft !== null && daysLeft < 0)) verdict = 'At risk';

  return {
    total,
    done: done.length,
    open: open.length,
    percentDone: pct,
    score,
    verdict,
    daysLeft,
    blockers: blockers.map(({ key, summary, priority, status }) => ({ key, summary, priority, status })),
    unassigned: unassigned.map(({ key, summary }) => ({ key, summary })),
    risks,
  };
}

/** Clean a Jira summary into a release-note line. */
export function noteLine(summary) {
  let s = summary.replace(/^\s*\[[^\]]*\]\s*/, '').replace(/\s+/g, ' ').trim();
  s = s.replace(/[.\s]+$/, '');
  if (!s) return '';
  return s.charAt(0).toUpperCase() + s.slice(1);
}

/** Group done, customer-facing issues into release-note sections. */
export function groupForNotes(issues) {
  const sections = new Map();
  for (const i of issues) {
    if (!isDone(i) || isInternal(i)) continue;
    const title = sectionFor(i.type);
    const line = noteLine(i.summary);
    if (!line) continue;
    if (!sections.has(title)) sections.set(title, []);
    sections.get(title).push({ key: i.key, text: line });
  }
  const order = [...SECTION_ORDER.map((s) => s.title), 'Other changes'];
  return order.filter((t) => sections.has(t)).map((t) => ({ title: t, items: sections.get(t) }));
}

/** Markdown release notes. */
export function draftMarkdown(projectName, versionName, issues, { includeKeys = true } = {}) {
  const groups = groupForNotes(issues);
  const lines = [`# ${projectName} ${versionName} release notes`, ''];
  const count = groups.reduce((n, g) => n + g.items.length, 0);
  if (count === 0) {
    lines.push('No completed, customer-facing changes in this version yet.');
    return lines.join('\n');
  }
  lines.push(`This release includes ${count} change${count > 1 ? 's' : ''}.`, '');
  for (const g of groups) {
    lines.push(`## ${g.title}`, '');
    for (const it of g.items) lines.push(`- ${it.text}${includeKeys ? ` (${it.key})` : ''}`);
    lines.push('');
  }
  return lines.join('\n').trimEnd();
}

const esc = (s) =>
  String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

function inline(s) {
  return esc(s)
    .replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')
    .replace(/`([^`]+)`/g, '<code>$1</code>');
}

/** Convert the small Markdown subset Shipnote and Rovo produce into Confluence storage format. */
export function markdownToStorage(md) {
  const out = [];
  let list = null;
  const closeList = () => {
    if (list) out.push(`</${list}>`);
    list = null;
  };
  for (const raw of String(md).split(/\r?\n/)) {
    const line = raw.trimEnd();
    let m;
    if (!line.trim()) {
      closeList();
    } else if ((m = line.match(/^(#{1,6})\s+(.*)$/))) {
      closeList();
      const level = Math.min(m[1].length, 6);
      out.push(`<h${level}>${inline(m[2])}</h${level}>`);
    } else if ((m = line.match(/^\s*[-*]\s+(.*)$/))) {
      if (list !== 'ul') {
        closeList();
        out.push('<ul>');
        list = 'ul';
      }
      out.push(`<li>${inline(m[1])}</li>`);
    } else if ((m = line.match(/^\s*\d+[.)]\s+(.*)$/))) {
      if (list !== 'ol') {
        closeList();
        out.push('<ol>');
        list = 'ol';
      }
      out.push(`<li>${inline(m[1])}</li>`);
    } else {
      closeList();
      out.push(`<p>${inline(line)}</p>`);
    }
  }
  closeList();
  return out.join('');
}

/** Quote a value for JQL. */
export function jqlString(v) {
  return '"' + String(v).replace(/\\/g, '\\\\').replace(/"/g, '\\"') + '"';
}

export function isValidProjectKey(k) {
  return typeof k === 'string' && /^[A-Z][A-Z0-9_]{0,49}$/.test(k);
}
