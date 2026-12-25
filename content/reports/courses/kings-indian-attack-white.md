# Course report: kings-indian-attack-white

Written in Phase 9 (2026-12-25). Engine results: [../engine/kings-indian-attack-white.md](../engine/kings-indian-attack-white.md).

**18 lines** (1 main, 17 side). Below the target of about 25, above the minimum of 15. Not padded.

White starts with 1.Nf3 and 2.g3, plays Bg2 and castles. The centre moves then depend on Black:
d3, d4 or c4.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

12 of the 18 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| sicilian-setup (main) | Against 1...d5 and ...c5: 5.d3 | 5.d3 | Lichess |
| sicilian-invitation | Against 1...c5: 2.g3 | 3.Bg2 | Wikibooks |
| reversed-grunfeld-nf6 | Reversed Grünfeld: 4.d4 Nf6 | 5.O-O | Lichess |
| reversed-grunfeld-e6 | Reversed Grünfeld: 4.d4 e6 | 5.O-O | Lichess (all texts AI-written) |
| pachman | Pachman System: 2...g6 | 6.c4 | Engine (all texts AI-written) |
| omega-delta | Omega-Delta Gambit: 2...e5 | 3.Nxe5 | Engine (all texts AI-written) |
| keres-nd7 | Keres Variation: 2...Bg4 3.Bg2 Nd7 | 4.c4 | Engine (all texts AI-written) |
| keres-c6 | Keres Variation: 2...c6 3.Bg2 Bg4 | 9.Ne1 | Engine (all texts AI-written) |
| pseudo-catalan | 2...c6 3.Bg2 Nf6 4.O-O Bg4 5.d4 | 6.h3 | Engine (all texts AI-written) |
| bf5-nh4 | Against ...c6 and ...Bf5: 6.Nh4 | 6.Nh4 | Lichess |
| bf5-c4-dxc4 | Against ...c6 and ...Bf5: 6.c4 dxc4 | 7.Ne5 | Engine (all texts AI-written) |
| bf5-c4-e6 | Against ...c6 and ...Bf5: 6.c4 e6 | 7.cxd5 | Engine (all texts AI-written) |
| qgd-setup | Against ...e6 and ...Be7 | 5.c4 | Engine (all texts AI-written) |
| neo-catalan-d4 | Neo-Catalan Declined: 7.e3 d4 | 8.Ne5 | Engine (all texts AI-written) |
| neo-catalan-nc6 | Neo-Catalan Declined: 7.e3 Nc6 | 8.d4 | Engine (all texts AI-written) |
| wahls | Against the double fianchetto: 5...d5 | 6.c4 | Engine |
| spassky | Spassky's 2...b5 | 3.d3 | Engine (all texts AI-written) |
| dutch-setup | Against 1...f5 | 2.g3 | Wikibooks |

Texts: 13 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 85 AI-written
(course summary not counted). 12 lines have AI-written texts only.
Mistakes listed: 0.
Engine check: 98 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

Sourced course moves that lose 35 cp or more (the limit for a flag is 80 cp):

- `wahls`: 5.d3 loses 36 cp against c4.

## Left out

16 of the 34 candidate lines were left out. Most are odd first moves for Black (1...Na6,
1...Nh6, 1...f6 and similar) where the sources do not use this set-up at all. The Yugoslav
Variation (4...Bg4) was left out because it would give White a second move in a position that
`pseudo-catalan` already trains. The plan expected 25 lines.
