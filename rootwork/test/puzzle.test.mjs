import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buildSync } from 'esbuild';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const out = join(mkdtempSync(join(tmpdir(), 'rw-')), 'puzzle.mjs');
buildSync({ entryPoints: ['src/shared/puzzle.ts'], outfile: out, bundle: true, format: 'esm', platform: 'node' });
const P = await import(pathToFileURL(out).href);

const dates = [];
for (let i = 0; i < 120; i++) dates.push(new Date(Date.UTC(2026, 11, 1) + i * 86400000).toISOString().slice(0, 10));

test('generation is deterministic', () => {
  assert.deepEqual(P.generate('2026-12-07'), P.generate('2026-12-07'));
  assert.notDeepEqual(P.generate('2026-12-07').solution, P.generate('2026-12-08').solution);
});

test('every daily puzzle is a spanning tree, scrambled, and solvable at par', () => {
  for (const d of dates) {
    const p = P.generate(d);
    const n = p.size * p.size;
    assert.equal(p.solution.length, n);
    // edge count of a spanning tree is n-1
    const bits = p.solution.reduce((a, m) => a + [1, 2, 4, 8].filter((b) => m & b).length, 0);
    assert.equal(bits / 2, n - 1, d);
    assert.ok(p.solution.every((m) => m !== 0), `no empty tiles ${d}`);
    const zero = new Array(n).fill(0);
    assert.equal(P.isSolved(p, zero), false, `starts unsolved ${d}`);
    const fix = p.solution.map((m, c) => P.tapsBetween(m, p.start[c], m));
    assert.equal(fix.reduce((a, b) => a + b, 0), p.par);
    assert.ok(P.isSolved(p, fix), `par solution solves ${d}`);
    // a full extra turn keeps it solved
    assert.ok(P.isSolved(p, fix.map((t) => t + 4)));
  }
});

test('size grows through the week', () => {
  assert.equal(P.sizeFor('2026-12-07'), 5); // Monday
  assert.equal(P.sizeFor('2026-12-13'), 8); // Sunday
});

test('day numbers count from Dec 1 2026', () => {
  assert.equal(P.dayNumber('2026-12-01'), 1);
  assert.equal(P.dayNumber('2026-12-08'), 8);
});

test('one wrong tile is not solved', () => {
  const p = P.generate('2026-12-09');
  const fix = p.solution.map((m, c) => P.tapsBetween(m, p.start[c], m));
  const c = p.solution.findIndex((m) => P.rotate(m, 1) !== m);
  fix[c] += 1;
  assert.equal(P.isSolved(p, fix), false);
});

test('score ranks taps before time', () => {
  assert.ok(P.scoreOf(10, 500) < P.scoreOf(11, 5));
});
