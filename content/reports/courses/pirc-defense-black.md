# Course report: pirc-defense-black

Written in Phase 9 (2026-12-25). Engine results: [../engine/pirc-defense-black.md](../engine/pirc-defense-black.md).

**15 lines** (1 main, 14 side). At the minimum of 15, below the target of about 25. Not padded.

Black plays 2...Nf6 and 3...g6 with a quick ...Bg7. Against 4.Be3 Black starts with 4...c6.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

14 of the 15 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| classical-quiet (main) | Classical: 5.Be2 O-O 6.O-O c6 | 6...c6 | Lichess |
| classical-h3 | Classical: 5.h3 | 5...O-O | Engine (all texts AI-written) |
| austrian-be3 | Austrian Attack: 6.Be3 | 6...Ng4 | Engine |
| austrian-e5 | Austrian Attack: 6.e5 | 7...c5 | Engine (all texts AI-written) |
| austrian-bd3 | Austrian Attack: 6.Bd3 | 6...Nc6 | Engine (all texts AI-written) |
| austrian-bc4 | Austrian Attack: 5.Bc4 | 5...Nxe4 | Engine (all texts AI-written) |
| attack-150 | 150 Attack: 4.Be3 c6 5.Qd2 | 5...b5 | Engine (all texts AI-written) |
| jansa | 4.Be3 c6 5.h3 | 5...Bg7 | Engine (all texts AI-written) |
| bayonet-h4 | Bayonet Attack: 4.Be2 Bg7 5.h4 | 5...h5 | Engine |
| chinese-g4 | Chinese Variation: 5.g4 | 5...O-O | Engine (all texts AI-written) |
| byrne | Byrne Variation: 4.Bg5 | 7...Nfd7 | Engine |
| kholmov | Kholmov System: 4.Bc4 | 4...Bg7 | Engine (all texts AI-written) |
| sveshnikov-g3 | 4.g3 | 4...Bg7 | Engine (all texts AI-written) |
| lions-jaw | 3.f3 | 3...e5 | Engine |
| roscher | Roscher Gambit: 3.Nf3 | 3...Nxe4 | Engine |

Texts: 18 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 62 AI-written
(course summary not counted). 9 lines have AI-written texts only.
Mistakes listed: 1, losing more than 80 cp in the engine check.
Engine check: 78 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

Sourced course moves that lose 35 cp or more (the limit for a flag is 80 cp):

- `austrian-e5`: 6...Nfd7 loses 56 cp against dxe5.
- `classical-quiet`: 1...d6 loses 35 cp against e5.

## Left out

5 of the 20 candidate lines were left out: rare second moves for White (2.f4, 2.h4, 2.g4, 2.Bb5+
and 2.Nf3).
