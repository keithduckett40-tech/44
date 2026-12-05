import type { IncomingMessage, ServerResponse } from 'node:http';
import { context, createServer, getServerPort, reddit, redis } from '@devvit/web/server';
import { generate, isSolved, scoreOf, todayUTC, dayNumber } from '../shared/puzzle.js';

type Json = Record<string, unknown>;

function send(res: ServerResponse, status: number, body: Json): void {
  res.writeHead(status, { 'Content-Type': 'application/json' });
  res.end(JSON.stringify(body));
}

async function readJson(req: IncomingMessage): Promise<Json> {
  const chunks: Buffer[] = [];
  for await (const chunk of req) chunks.push(chunk as Buffer);
  if (!chunks.length) return {};
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8')) as Json;
  } catch {
    return {};
  }
}

const keys = {
  board: (date: string) => `board:${date}`, // zset member=username score=scoreOf
  result: (date: string) => `result:${date}`, // hash username -> JSON result
  stats: (date: string) => `stats:${date}`, // hash solvers, totalTaps
  streak: (user: string) => `streak:${user}`, // hash last, current, best
  posted: (date: string) => `posted:${date}`, // postId of the day's post
};

function puzzleDateFromContext(): string {
  const d = (context.postData as { date?: string } | undefined)?.date;
  return typeof d === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(d) ? d : todayUTC();
}

function prevDay(date: string): string {
  const t = Date.parse(`${date}T00:00:00Z`) - 86400000;
  return new Date(t).toISOString().slice(0, 10);
}

async function topBoard(date: string, n = 10) {
  const rows = await redis.zRange(keys.board(date), 0, n - 1, { by: 'rank' });
  const out: { rank: number; user: string; taps: number; seconds: number }[] = [];
  for (const [i, row] of rows.entries()) {
    out.push({
      rank: i + 1,
      user: row.member,
      taps: Math.floor(row.score / 100000),
      seconds: row.score % 100000,
    });
  }
  return out;
}

async function dayStats(date: string) {
  const s = await redis.hGetAll(keys.stats(date));
  const solvers = Number(s.solvers ?? 0);
  const totalTaps = Number(s.totalTaps ?? 0);
  return { solvers, avgTaps: solvers ? Math.round(totalTaps / solvers) : 0 };
}

async function streakOf(user: string) {
  const s = await redis.hGetAll(keys.streak(user));
  return { current: Number(s.current ?? 0), best: Number(s.best ?? 0), last: s.last ?? '' };
}

async function handleInit(res: ServerResponse) {
  const date = puzzleDateFromContext();
  const user = context.username ?? null;
  const p = generate(date);
  const result = user ? await redis.hGet(keys.result(date), user) : undefined;
  send(res, 200, {
    date,
    number: p.number,
    size: p.size,
    par: p.par,
    isToday: date === todayUTC(),
    user,
    result: result ? JSON.parse(result) : null,
    streak: user ? await streakOf(user) : null,
    board: await topBoard(date),
    stats: await dayStats(date),
  });
}

async function handleSolve(req: IncomingMessage, res: ServerResponse) {
  const user = context.username;
  if (!user) return send(res, 401, { error: 'Log in to Reddit to save your score.' });
  const body = await readJson(req);
  const date = puzzleDateFromContext();
  const p = generate(date);
  const taps = Array.isArray(body.taps) ? (body.taps as unknown[]).map((t) => Number(t) || 0) : [];
  const seconds = Math.max(1, Math.floor(Number(body.seconds) || 0));
  if (taps.length !== p.solution.length || !isSolved(p, taps)) {
    return send(res, 400, { error: 'That board is not solved yet.' });
  }
  const tapCount = Math.max(p.par, Math.floor(Number(body.tapCount) || 0));

  const existing = await redis.hGet(keys.result(date), user);
  if (existing) {
    return send(res, 200, { ok: true, firstSolve: false, result: JSON.parse(existing) });
  }

  const result = { taps: tapCount, seconds, par: p.par };
  await redis.hSet(keys.result(date), { [user]: JSON.stringify(result) });
  await redis.zAdd(keys.board(date), { member: user, score: scoreOf(tapCount, seconds) });
  await redis.hIncrBy(keys.stats(date), 'solvers', 1);
  await redis.hIncrBy(keys.stats(date), 'totalTaps', tapCount);

  // Streaks only count puzzles solved on their own day.
  if (date === todayUTC()) {
    const s = await streakOf(user);
    const current = s.last === prevDay(date) ? s.current + 1 : s.last === date ? s.current : 1;
    const best = Math.max(s.best, current);
    await redis.hSet(keys.streak(user), { last: date, current: String(current), best: String(best) });
  }

  const rank = await redis.zRank(keys.board(date), user);
  send(res, 200, {
    ok: true,
    firstSolve: true,
    result,
    rank: rank === undefined ? null : rank + 1,
    streak: await streakOf(user),
    board: await topBoard(date),
    stats: await dayStats(date),
  });
}

async function createDailyPost(date = todayUTC()) {
  const existing = await redis.get(keys.posted(date));
  if (existing) return { postId: existing, created: false };
  const p = generate(date);
  const post = await reddit.submitCustomPost({
    subredditName: context.subredditName!,
    title: `Rootwork #${dayNumber(date)}: grow today's ${p.size}x${p.size} root network (${date})`,
    postData: { date },
    textFallback: { text: `Rootwork #${dayNumber(date)}: a daily rotate-the-roots puzzle. Open on new Reddit or the app to play.` },
  });
  await redis.set(keys.posted(date), post.id);
  return { postId: post.id, created: true };
}

async function handle(req: IncomingMessage, res: ServerResponse) {
  const url = new URL(req.url ?? '/', 'http://localhost');
  try {
    switch (url.pathname) {
      case '/api/init':
        return await handleInit(res);
      case '/api/solve':
        return await handleSolve(req, res);
      case '/internal/menu/post-create': {
        const { postId } = await createDailyPost();
        return send(res, 200, {
          showToast: { text: "Today's Rootwork is posted", appearance: 'success' },
          navigateTo: `https://reddit.com/r/${context.subredditName}/comments/${postId.replace('t3_', '')}`,
        });
      }
      case '/internal/triggers/on-app-install':
      case '/internal/cron/daily-post':
        await createDailyPost();
        return send(res, 200, { status: 'ok' });
      default:
        return send(res, 404, { error: 'not found' });
    }
  } catch (err) {
    console.error('rootwork error', url.pathname, err);
    return send(res, 500, { error: 'Something went wrong. Try again.' });
  }
}

const server = createServer((req, res) => {
  void handle(req, res);
});
server.on('error', (err) => console.error('server error', err));
server.listen(getServerPort());
