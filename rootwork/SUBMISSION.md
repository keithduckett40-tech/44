# Devpost submission text: Reddit's Game of the Day Hackathon

**Project name:** Rootwork

**Tagline:** Rotate the roots, light the seed. A new board grows every day.

## Inspiration
Daily puzzles work on Reddit because everyone plays the same board and compares notes in the comments. We wanted a puzzle that takes two minutes, feels calm, and still has a clear score to beat.

## What it does
Rootwork posts a new board to the subreddit every day at midnight UTC. Each tile holds a piece of root. Tap to rotate. Connect every root back to the glowing seed with no loose ends, and the whole board lights up. Boards grow from 5×5 on Monday to 8×8 on Sunday.

- Everyone plays the same board each day
- Daily top-10 leaderboard ranked by taps, then time, with a par to beat
- Streaks for solving on the day
- Community stats: how many solved, average taps
- Spoiler-free result line to paste in the comments
- Posts itself daily; mods can also post from the subreddit menu

## How we built it
Devvit Web with a plain TypeScript and SVG client and a Devvit server using Redis. Puzzles are random spanning trees grown from the seed and scrambled, generated from the date so they need no stored content and never run out. The same engine runs on the server, which re-checks each solve before it counts.

## Challenges
Making every generated board solvable, unsolved at the start, and fair across sizes. Automated tests check 120 days of boards.

## What's next
Weekly leagues, themed seasons with new tile art, and a "community par" that shows the subreddit's best score live.

## Links to fill in
- Reddit post running the game: (after upload)
- App listing: https://developers.reddit.com/apps/rootwork
- Code: https://github.com/keithduckett40-tech/44/tree/claude/project-thread-fpfllu/rootwork
