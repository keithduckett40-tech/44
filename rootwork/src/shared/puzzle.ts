// Rootwork puzzle engine, shared by client and server.
// A puzzle is a grid of root tiles. Each tile has fixed connections that the
// player can only rotate. The goal: rotate every tile so all roots join into
// one network grown from the seed in the middle, with no loose ends.

export const N = 1;
export const E = 2;
export const S = 4;
export const W = 8;
const DIRS = [N, E, S, W] as const;
const OPP: Record<number, number> = { [N]: S, [E]: W, [S]: N, [W]: E };
const DX: Record<number, number> = { [N]: 0, [E]: 1, [S]: 0, [W]: -1 };
const DY: Record<number, number> = { [N]: -1, [E]: 0, [S]: 1, [W]: 0 };

export const EPOCH = '2026-12-01';

export type Puzzle = {
  date: string;
  number: number;
  size: number;
  seed: number; // index of the seed cell
  solution: number[]; // connection mask per cell, as generated
  start: number[]; // rotation (0-3, quarter turns clockwise) applied at start
  par: number; // fewest taps needed
};

/** Rotate a mask clockwise by `turns` quarter turns. */
export function rotate(mask: number, turns: number): number {
  let m = mask;
  for (let i = 0; i < ((turns % 4) + 4) % 4; i++) {
    m = ((m << 1) | (m >> 3)) & 15;
  }
  return m;
}

function hashString(s: string): number {
  let h = 2166136261 >>> 0;
  for (let i = 0; i < s.length; i++) {
    h ^= s.charCodeAt(i);
    h = Math.imul(h, 16777619) >>> 0;
  }
  return h >>> 0;
}

/** Small deterministic PRNG (mulberry32). */
export function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function dayNumber(date: string): number {
  const ms = Date.parse(`${date}T00:00:00Z`) - Date.parse(`${EPOCH}T00:00:00Z`);
  return Math.floor(ms / 86400000) + 1;
}

export function todayUTC(now = new Date()): string {
  return now.toISOString().slice(0, 10);
}

/** Grid grows through the week: Monday 5x5 up to Sunday 8x8. */
export function sizeFor(date: string): number {
  const dow = new Date(`${date}T00:00:00Z`).getUTCDay(); // 0 = Sunday
  return [8, 5, 5, 6, 6, 7, 7][dow]!;
}

/** Fewest clockwise taps to turn `from` into the same shape as `target`. */
export function tapsBetween(mask: number, startTurns: number, solvedMask: number): number {
  for (let t = 0; t < 4; t++) {
    if (rotate(mask, startTurns + t) === solvedMask) return t;
  }
  return 0;
}

export function generate(date: string): Puzzle {
  const size = sizeFor(date);
  const r = rng(hashString(`rootwork:${date}`));
  const cells = size * size;
  const seed = Math.floor(size / 2) * size + Math.floor(size / 2);
  const mask = new Array<number>(cells).fill(0);
  const inTree = new Array<boolean>(cells).fill(false);
  inTree[seed] = true;

  // Randomised Prim's growth from the seed. Prefer branches that keep tiles
  // to at most 3 connections so the board reads as roots, not a lattice.
  type Edge = { from: number; dir: number };
  const frontier: Edge[] = [];
  const pushEdges = (c: number) => {
    for (const d of DIRS) {
      const x = (c % size) + DX[d]!;
      const y = Math.floor(c / size) + DY[d]!;
      if (x < 0 || y < 0 || x >= size || y >= size) continue;
      frontier.push({ from: c, dir: d });
    }
  };
  pushEdges(seed);
  let added = 1;
  while (added < cells && frontier.length) {
    const i = Math.floor(r() * frontier.length);
    const { from, dir } = frontier[i]!;
    frontier.splice(i, 1);
    const to = from + DX[dir]! + DY[dir]! * size;
    if (inTree[to]) continue;
    const degree = [N, E, S, W].filter((d) => mask[from]! & d).length;
    if (degree >= 3 && r() < 0.85) {
      frontier.push({ from, dir }); // try again later; 15% chance to accept keeps progress
      continue;
    }
    mask[from]! |= dir;
    mask[to]! |= OPP[dir]!;
    inTree[to] = true;
    added++;
    pushEdges(to);
  }

  // Scramble: every tile gets a random rotation that changes its shape where possible.
  const start = mask.map((m) => {
    const options = [1, 2, 3].filter((t) => rotate(m, t) !== m);
    if (!options.length) return 0;
    return options[Math.floor(r() * options.length)]!;
  });

  // Rotation is stored as turns applied to the solution mask; the tile shown is
  // rotate(solution, start). Taps needed to restore = (4 - start) mod period.
  let par = 0;
  for (let c = 0; c < cells; c++) {
    par += tapsBetween(mask[c]!, start[c]!, mask[c]!);
  }

  return { date, number: dayNumber(date), size, seed, solution: mask, start, par };
}

/** Current mask of each tile given taps applied by the player. */
export function currentMasks(p: Puzzle, taps: number[]): number[] {
  return p.solution.map((m, c) => rotate(m, p.start[c]! + (taps[c] ?? 0)));
}

/** Cells reachable from the seed through mutually matching connections. */
export function litCells(size: number, seed: number, masks: number[]): Set<number> {
  const lit = new Set<number>([seed]);
  const queue = [seed];
  while (queue.length) {
    const c = queue.shift()!;
    for (const d of DIRS) {
      if (!(masks[c]! & d)) continue;
      const x = (c % size) + DX[d]!;
      const y = Math.floor(c / size) + DY[d]!;
      if (x < 0 || y < 0 || x >= size || y >= size) continue;
      const n = y * size + x;
      if (!(masks[n]! & OPP[d]!)) continue;
      if (!lit.has(n)) {
        lit.add(n);
        queue.push(n);
      }
    }
  }
  return lit;
}

/** Solved when every connection is matched (no loose ends) and all tiles are lit. */
export function isSolved(p: Puzzle, taps: number[]): boolean {
  const masks = currentMasks(p, taps);
  const { size } = p;
  for (let c = 0; c < masks.length; c++) {
    for (const d of DIRS) {
      if (!(masks[c]! & d)) continue;
      const x = (c % size) + DX[d]!;
      const y = Math.floor(c / size) + DY[d]!;
      if (x < 0 || y < 0 || x >= size || y >= size) return false;
      if (!(masks[y * size + x]! & OPP[d]!)) return false;
    }
  }
  return litCells(size, p.seed, masks).size === masks.length;
}

/** Score for ranking: fewer taps first, then faster. Lower is better. */
export function scoreOf(taps: number, seconds: number): number {
  return taps * 100000 + Math.min(seconds, 99999);
}
