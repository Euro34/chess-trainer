# Course report: ponziani-white

Written in Phase 9 (2026-12-25). Engine results: [../engine/ponziani-white.md](../engine/ponziani-white.md).

**8 lines** (1 main, 7 side). Below the minimum of 15: the sources hold no more lines for this repertoire. The owner accepted
this exception. Not padded.

White plays 3.c3, answers 3...d5 with 4.Qa4 and 3...Nf6 with 4.d4.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

6 of the 8 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| jaenisch (main) | Jaenisch Counterattack: 3...Nf6 | 5.Bd3 | Wikibooks |
| leonhardt | Leonhardt Variation: 3...d5 4.Qa4 Nf6 | 5.Nxe5 | Engine |
| caro-gambit | Caro Gambit: 3...d5 4.Qa4 Bd7 | 5.exd5 | Engine |
| steinitz | Steinitz Variation: 3...d5 4.Qa4 f6 | 5.d3 | Engine |
| countergambit | Ponziani Countergambit, Schmidt Attack: 3...f5 | 5.d5 | Lichess |
| romanishin | Romanishin Variation: 3...Be7 | 4.d4 | Engine (all texts AI-written) |
| reti | Réti Variation: 3...Nge7 | 4.Bc4 | Engine (all texts AI-written) |
| d6 | 3...d6 | 4.d4 | Engine |

Texts: 24 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 17 AI-written
(course summary not counted). 2 lines have AI-written texts only.
Mistakes listed: 1, losing more than 80 cp in the engine check.
Engine check: 39 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

Sourced course moves that lose 35 cp or more (the limit for a flag is 80 cp):

- `jaenisch`: 3.c3 loses 66 cp against Bb5.
- `countergambit`: 5.d5 loses 49 cp against exf5.

## Left out

No candidate line was left out. The Vuković Gambit (4.d4 Nxe4 5.d5 Bc5) is not included, because
the course plays 5.Bd3.
