# Rootwork

A daily rotate-the-roots puzzle for Reddit, built on Devvit Web.

Every day at midnight UTC a new board grows in the subreddit. Each tile holds a piece of root. Tap a tile to turn it. Join every root back to the glowing seed in the middle, with no loose ends. When the network is whole, the board lights up.

![Solved board](assets/solved-dark.png)

## How to play

- Tap any tile to rotate it a quarter turn clockwise.
- A root glows green once it connects back to the seed.
- You win when every tile glows and no root points at nothing.
- Fewer taps ranks higher. Time breaks ties. Each board shows a **par**, the fewest taps that solve it.
- Boards grow through the week: 5×5 on Monday and Tuesday, up to 8×8 on Sunday.

## The daily loop

- **One puzzle a day, the same for everyone.** The board is generated from the date, so the whole subreddit plays the same roots.
- **Daily leaderboard.** The top 10 growers of the day, ranked by taps and then time, show beside the board.
- **Streaks.** Solve on the puzzle's own day to keep your streak growing. Your current and best streaks are shown.
- **Community stats.** See how many people solved today's board and the average number of taps.
- **Shareable result.** Copy a spoiler-free result line (for example `Rootwork #8 🌱🌱🌱🌱 34 taps (par 31) in 1:12`) to post in the comments.
- **Automatic posting.** The app posts each day's board by itself at 00:05 UTC. Moderators can also post it from the subreddit menu with "Post today's Rootwork".

## How it works

- `src/shared/puzzle.ts`: deterministic puzzle generator (seeded by date), solved check, and scoring. Shared by the client and server, so the server re-checks every solve instead of trusting the client.
- `src/server/index.ts`: Devvit Web server. `/api/init` returns the day's puzzle info, the player's result, streak and leaderboard. `/api/solve` verifies the board and records the score in Redis. Internal endpoints create the daily post from the menu, on install, and on the daily schedule.
- `src/client/`: the game UI in plain TypeScript and SVG. Works on desktop and mobile, light and dark mode.

Each puzzle is a random spanning tree grown outward from the seed, then scrambled. The tests check 120 days of puzzles to make sure every one starts unsolved and is solvable at par.

## Develop

```bash
npm install
npm test          # puzzle engine tests
npm run typecheck
npm run build     # outputs dist/client and dist/server
npx devvit login
npx devvit playtest <your-test-subreddit>
npx devvit upload
```

## License

BSD-3-Clause
