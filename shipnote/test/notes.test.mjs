import test from 'node:test';
import assert from 'node:assert/strict';
import { toLite, readiness, draftMarkdown, markdownToStorage, noteLine, jqlString, isValidProjectKey } from '../src/lib/notes.js';

const mk = (key, summary, type, cat, priority = 'Medium', assignee = 'Ann', labels = []) =>
  toLite({ key, fields: { summary, issuetype: { name: type }, status: { name: cat, statusCategory: { key: cat } }, priority: { name: priority }, assignee: assignee ? { displayName: assignee } : null, labels } });

const issues = [
  mk('A-1', 'add dark mode toggle.', 'Story', 'done'),
  mk('A-2', '[iOS] Crash when opening settings', 'Bug', 'done'),
  mk('A-3', 'Upgrade build pipeline', 'Task', 'done', 'Low', 'Bo', ['internal']),
  mk('A-4', 'Payment fails on retry', 'Bug', 'indeterminate', 'Highest'),
  mk('A-5', 'Export to CSV', 'Story', 'new', 'Medium', null),
];

test('readiness counts, blockers and verdict', () => {
  const r = readiness(issues, { releaseDate: '2026-12-10' }, new Date('2026-12-08T12:00:00Z'));
  assert.equal(r.total, 5);
  assert.equal(r.done, 3);
  assert.equal(r.percentDone, 60);
  assert.equal(r.score, 50);
  assert.equal(r.verdict, 'At risk');
  assert.deepEqual(r.blockers.map((b) => b.key), ['A-4']);
  assert.deepEqual(r.unassigned.map((b) => b.key), ['A-5']);
  assert.equal(r.daysLeft, 2);
  assert.ok(r.risks.some((x) => x.includes('not started')));
});

test('ready and empty verdicts', () => {
  assert.equal(readiness([issues[0]]).verdict, 'Ready to ship');
  assert.equal(readiness([]).verdict, 'Empty');
  const overdue = readiness([issues[4]], { releaseDate: '2026-12-01' }, new Date('2026-12-05'));
  assert.equal(overdue.verdict, 'At risk');
  assert.ok(overdue.risks.some((x) => x.includes('passed')));
});

test('notes group done public issues and clean lines', () => {
  const md = draftMarkdown('Acme', '2.4', issues);
  assert.match(md, /^# Acme 2.4 release notes/);
  assert.match(md, /## New features\n\n- Add dark mode toggle \(A-1\)/);
  assert.match(md, /## Bug fixes\n\n- Crash when opening settings \(A-2\)/);
  assert.ok(!md.includes('A-3'));
  assert.ok(!md.includes('A-4'));
  assert.ok(md.indexOf('New features') < md.indexOf('Bug fixes'));
  assert.match(draftMarkdown('Acme', '1', []), /No completed/);
});

test('noteLine', () => {
  assert.equal(noteLine('  [web]  fix   login. '), 'Fix login');
});

test('markdown to storage', () => {
  const s = markdownToStorage('# T\n\nHi <b> & **bold**\n\n- a\n- `b`\n\n1. x\n2) y');
  assert.equal(s, '<h1>T</h1><p>Hi &lt;b&gt; &amp; <strong>bold</strong></p><ul><li>a</li><li><code>b</code></li></ul><ol><li>x</li><li>y</li></ol>');
});

test('jql quoting and keys', () => {
  assert.equal(jqlString('a"b\\c'), '"a\\"b\\\\c"');
  assert.ok(isValidProjectKey('ABC1'));
  assert.ok(!isValidProjectKey('abc'));
  assert.ok(!isValidProjectKey('A B'));
});
