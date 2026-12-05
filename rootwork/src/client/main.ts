import {
  N, E, S, W,
  generate, currentMasks, litCells, isSolved, todayUTC,
  type Puzzle,
} from '../shared/puzzle.js';

type BoardRow = { rank: number; user: string; taps: number; seconds: number };
type Streak = { current: number; best: number; last: string };
type InitData = {
  date: string; number: number; size: number; par: number; isToday: boolean;
  user: string | null;
  result: { taps: number; seconds: number; par: number } | null;
  streak: Streak | null;
  board: BoardRow[];
  stats: { solvers: number; avgTaps: number };
};

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const boardEl = $('board');

let puzzle: Puzzle;
let taps: number[] = [];
let tapCount = 0;
let startedAt = 0;
let elapsed = 0;
let timer: number | undefined;
let done = false;
let me: string | null = null;
let online = true;

function fmt(sec: number): string {
  return `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')}`;
}

function storageKey(): string {
  return `rootwork:${puzzle.date}`;
}

function saveLocal() {
  try {
    localStorage.setItem(storageKey(), JSON.stringify({ taps, tapCount, elapsed: currentSeconds(), done }));
  } catch { /* storage may be unavailable */ }
}

function loadLocal() {
  try {
    const raw = localStorage.getItem(storageKey());
    if (!raw) return;
    const s = JSON.parse(raw);
    if (Array.isArray(s.taps) && s.taps.length === taps.length) {
      taps = s.taps; tapCount = s.tapCount || 0; elapsed = s.elapsed || 0;
    }
  } catch { /* ignore */ }
}

function currentSeconds(): number {
  return Math.floor(elapsed + (startedAt ? (Date.now() - startedAt) / 1000 : 0));
}

function tick() {
  $('time').textContent = fmt(currentSeconds());
}

function startTimer() {
  if (startedAt || done) return;
  startedAt = Date.now();
  timer = window.setInterval(tick, 500);
}

function stopTimer() {
  elapsed = currentSeconds();
  startedAt = 0;
  if (timer) clearInterval(timer);
}

function tileSvg(mask: number, isSeed: boolean): string {
  const ends: Record<number, string> = { [N]: '50,0', [E]: '100,50', [S]: '50,100', [W]: '0,50' };
  const degree = [N, E, S, W].filter((d) => mask & d).length;
  let paths = '';
  for (const d of [N, E, S, W]) {
    if (mask & d) {
      const [x, y] = ends[d]!.split(',');
      // slight curve so roots look organic
      const cx = d === N || d === S ? 50 + (d === N ? 6 : -6) : Number(x) * 0.5 + 25;
      const cy = d === E || d === W ? 50 + (d === E ? -6 : 6) : Number(y) * 0.5 + 25;
      paths += `<path d="M50,50 Q${cx},${cy} ${x},${y}"/>`;
    }
  }
  const knot = degree >= 2 ? '<circle class="knot" cx="50" cy="50" r="9"/>' : '';
  const bud = degree === 1 && !isSeed ? '<circle class="bud knot" cx="50" cy="50" r="13"/>' : '';
  const core = isSeed ? '<circle class="core" cx="50" cy="50" r="17"/>' : '';
  return `<svg viewBox="0 0 100 100" aria-hidden="true">${paths}${knot}${bud}${core}</svg>`;
}

function render() {
  const masks = currentMasks(puzzle, taps);
  const lit = litCells(puzzle.size, puzzle.seed, masks);
  boardEl.querySelectorAll<HTMLButtonElement>('.tile').forEach((el, c) => {
    el.classList.toggle('lit', lit.has(c));
    const svg = el.firstElementChild as SVGElement;
    svg.style.transform = `rotate(${(puzzle.start[c]! + taps[c]!) * 90}deg)`;
  });
  $('taps').textContent = String(tapCount);
  tick();
}

function buildBoard() {
  boardEl.style.setProperty('--n', String(puzzle.size));
  boardEl.innerHTML = '';
  puzzle.solution.forEach((mask, c) => {
    const b = document.createElement('button');
    b.className = 'tile';
    if (c === puzzle.seed) b.classList.add('seed');
    if ([N, E, S, W].filter((d) => mask & d).length === 1 && c !== puzzle.seed) b.classList.add('end');
    b.setAttribute('role', 'gridcell');
    b.setAttribute('aria-label', `Tile ${Math.floor(c / puzzle.size) + 1}, ${(c % puzzle.size) + 1}`);
    b.innerHTML = tileSvg(mask, c === puzzle.seed);
    b.addEventListener('click', () => onTap(c));
    boardEl.appendChild(b);
  });
}

function onTap(c: number) {
  if (done) return;
  startTimer();
  taps[c] = (taps[c]! + 1);
  tapCount++;
  render();
  saveLocal();
  if (isSolved(puzzle, taps)) void onSolved();
}

function shareText(t: number, sec: number): string {
  const diff = t - puzzle.par;
  const leaves = '🌱'.repeat(Math.max(1, Math.min(5, 5 - Math.floor(diff / Math.max(2, puzzle.par / 5)))));
  return `Rootwork #${puzzle.number} ${leaves}\n${t} taps (par ${puzzle.par}) in ${fmt(sec)}`;
}

async function onSolved() {
  done = true;
  stopTimer();
  saveLocal();
  boardEl.classList.add('done');
  const sec = Math.max(1, currentSeconds());
  $('win-line').textContent = `${tapCount} taps (par ${puzzle.par}) in ${fmt(sec)}`;
  $('win-rank').textContent = online ? 'Saving your score…' : 'Playing offline: score not saved.';
  $('win').classList.remove('hidden');
  if (!online) return;
  try {
    const r = await fetch('/api/solve', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ taps, tapCount, seconds: sec }),
    });
    const data = await r.json();
    if (!r.ok) { $('win-rank').textContent = data.error ?? 'Could not save your score.'; return; }
    if (data.firstSolve) {
      $('win-rank').textContent = data.rank ? `You're #${data.rank} of ${data.stats.solvers} growers today.` : 'Score saved.';
    } else {
      $('win-rank').textContent = `Your first solve today still counts: ${data.result.taps} taps in ${fmt(data.result.seconds)}.`;
    }
    if (data.streak) renderStreak(data.streak);
    if (data.board) renderBoard(data.board, data.stats);
  } catch {
    $('win-rank').textContent = 'Could not reach the server. Your solve is kept on this device.';
  }
}

function renderStreak(s: Streak) {
  const el = $('streak');
  el.classList.remove('hidden');
  el.innerHTML = `<span>🔥 ${s.current}-day streak</span><small>best ${s.best}</small>`;
}

function renderBoard(rows: BoardRow[], stats: { solvers: number; avgTaps: number }) {
  $('stats').textContent = stats.solvers
    ? `${stats.solvers} grower${stats.solvers === 1 ? '' : 's'} solved it · average ${stats.avgTaps} taps`
    : "No one has solved today's puzzle yet. Be the first.";
  $('leaders').innerHTML = rows
    .map((r) => `<li class="${r.user === me ? 'me' : ''}"><span>${r.rank}. u/${escapeHtml(r.user)}</span><span>${r.taps} · ${fmt(r.seconds)}</span></li>`)
    .join('');
}

function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]!));
}

async function init() {
  let data: InitData | null = null;
  try {
    const r = await fetch('/api/init');
    if (r.ok) data = await r.json();
  } catch { /* offline preview */ }
  online = !!data;
  const date = data?.date ?? todayUTC();
  puzzle = generate(date);
  taps = new Array(puzzle.solution.length).fill(0);
  me = data?.user ?? null;
  loadLocal();

  $('num').textContent = `#${puzzle.number}`;
  $('par').textContent = String(puzzle.par);
  $('sub').textContent = `${puzzle.size}×${puzzle.size} · ${date}${data && !data.isToday ? ' · past puzzle' : ''}`;
  buildBoard();

  if (data?.streak && data.streak.current > 0) renderStreak(data.streak);
  if (data) renderBoard(data.board, data.stats);

  if (data?.result || isSolved(puzzle, taps)) {
    done = true;
    boardEl.classList.add('done');
    if (data?.result) {
      tapCount = data.result.taps;
      elapsed = data.result.seconds;
      if (!isSolved(puzzle, taps)) taps = puzzle.start.map((s) => (4 - s) % 4);
    }
  }
  render();
}

$('close').addEventListener('click', () => $('win').classList.add('hidden'));
$('copy').addEventListener('click', async () => {
  const text = shareText(tapCount, Math.max(1, currentSeconds()));
  try { await navigator.clipboard.writeText(text); $('copy').textContent = 'Copied'; }
  catch { $('win-line').textContent = text; }
});

void init();
