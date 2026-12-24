# Course report: london-system-black

Written in Phase 6 (2026-12-25). Engine results: [../engine/london-system-black.md](../engine/london-system-black.md).

**7 lines** (1 main, 6 side). **This is the thinnest course, well below the minimum of 15.** The sources name
many London positions but rarely a Black answer, and none were padded.

Black answers 1.d4 with 1...Nf6 and meets 2.Nf3 with ...g6, ...Bg7 and ...d6 (or ...d5 against
an early Nc3). Against 2.Bf4 and 2.Nc3 Black plays 2...d5, because that is what the sources list.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

5 of the 7 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| fianchetto-be2 (main) | Fianchetto set-up: 5.Be2 | 5...O-O | Lichess |
| fianchetto-bd3 | Fianchetto set-up: 5.Bd3 | 5...c5 | Engine (all texts AI-written) |
| fianchetto-h3 | Fianchetto set-up: 5.h3 c5 | 6...Qb6 | Engine (all texts AI-written) |
| barry-attack | Barry Attack: 3.Nc3 d5 4.Bf4 Bg7 5.e3 | 6...c5 | Engine (all texts AI-written) |
| tarzan-attack | Barry Attack: 5.Qd2 (Tarzan Attack) | 5...O-O | Engine (all texts AI-written) |
| jobava-london | Jobava London: 2.Nc3 d5 3.Bf4 e6 | 3...e6 | Wikibooks |
| accelerated-e3 | Accelerated London: 2.Bf4 d5 3.e3 | 3...c5 | Engine (all texts AI-written) |

Texts: 6 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 44 AI-written.
5 lines have AI-written texts only. No mistakes are listed.
Engine check: 33 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

- No Black move loses 35 cp or more.

## Left out

- 2.Bf4 g6: no row or page title continues it, so the fianchetto set-up is trained only after 2.Nf3.
- 2.Bf4 e6: sourced, but it would give Black a second move in the same position as 2...d5.
- `2.Bf4` with only 2...d5 as the answer: dropped, because it repeats the start of `accelerated-e3`.
