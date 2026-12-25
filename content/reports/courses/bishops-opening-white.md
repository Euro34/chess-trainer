# Course report: bishops-opening-white

Written in Phase 9 (2026-12-25). Engine results: [../engine/bishops-opening-white.md](../engine/bishops-opening-white.md).

**15 lines** (1 main, 14 side). At the minimum of 15, below the target of about 25. Not padded.

White plays 2.Bc4 and usually supports the centre with d3. The knight often goes to c3 before
f4, as in the Vienna Game.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

11 of the 15 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| vienna-hybrid-f4 (main) | 2...Nc6 3.Nc3 Nf6 4.d3 Bc5 5.f4 | 7.Na4 | Engine |
| vienna-hybrid | 2...Nf6 3.d3 Nc6 4.Nc3 | 4.Nc3 | Lichess |
| paulsen | Paulsen Defence: 3.d3 c6 | 4.Nf3 | Engine |
| kitchener-folly | 3.d3 Be7 4.Nf3 O-O | 5.Nxe5 | Engine (all texts AI-written) |
| boi | Boi Variation: 2...Bc5 | 3.Nf3 | Wikibooks |
| lisitsyn | 2...c6 3.d4 d5 | 8.Ne2 | Lichess |
| calabrese | Calabrese Countergambit: 2...f5 | 3.d3 | Lichess |
| khan-gambit | Khan Gambit: 2...d5 | 3.exd5 | Engine |
| anderssen-gambit | Anderssen Gambit: 2...b5 | 4.Ba4 | Engine |
| d6 | 2...d6 | 3.Nf3 | Engine |
| be7 | 2...Be7 | 3.Qh5 | Engine |
| ne7 | 2...Ne7 | 3.Nf3 | Engine |
| qg5 | 2...Qg5 | 3.Nf3 | Engine |
| qh4 | 2...Qh4 | 3.Qe2 | Engine |
| g6 | 2...g6 | 3.d4 | Engine |

Texts: 28 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 48 AI-written
(course summary not counted). 1 lines have AI-written texts only.
Mistakes listed: 0.
Engine check: 59 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

Sourced course moves that lose 35 cp or more (the limit for a flag is 80 cp):

- `lisitsyn`: 8.Ne2 loses 41 cp against Nf3.

`vienna-hybrid-f4` was shortened. The sourced 7.h3 loses 87 cp against 7.Na4, so the line now ends
with 7.Na4 as the engine's move.

## Left out

2 of the 17 candidate lines were left out: 2...b5 3.Bxb5 f5 and 2...b6.
