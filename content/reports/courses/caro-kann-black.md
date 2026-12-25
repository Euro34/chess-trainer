# Course report: caro-kann-black

Written in Phase 9 (2026-12-25). Engine results: [../engine/caro-kann-black.md](../engine/caro-kann-black.md).

**25 lines** (1 main, 24 side). About the target of 25.

Black plays 4...Bf5 in the Classical Variation and 3...Bf5 in the Advance Variation.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

18 of the 25 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| classical-main (main) | Classical: 11.Bd2 Ngf6 12.O-O-O Be7 | 12...Be7 | Wikibooks |
| classical-bf4 | Classical: 11.Bf4 | 12...Bb4 | Wikibooks |
| classical-flohr | Classical, Flohr Variation: 6.Nh3 | 6...Nf6 | Engine |
| classical-maroczy | Classical, Maróczy Attack: 6.f4 | 6...e6 | Engine (all texts AI-written) |
| martian-gambit | Classical: 5.Ng5 and 7.Ne6 | 8...Bf5 | Engine |
| advance-short | Advance, Short Variation: 4.Nf3 | 6...Ne7 | Wikibooks |
| advance-c3 | Advance: 4.c3 | 5...c5 | Engine (all texts AI-written) |
| advance-tal | Advance, Tal Variation: 4.h4 | 7...Qa6 | Engine |
| advance-van-der-wiel | Advance, Van der Wiel Attack: 4.Nc3 | 10...Bxc5 | Wikibooks |
| advance-bayonet | Advance, Bayonet Attack: 4.g4 | 4...Be4 | Engine |
| advance-bd3 | Advance: 4.Bd3 | 6...Qb6 | Engine |
| exchange-rubinstein | Exchange: 4.Bd3 | 11...Rb8 | Engine |
| panov-herzog | Panov Attack: 7.d5 | 7...Na5 | Lichess |
| panov-bxc4 | Panov Attack: 7.Bxc4 | 7...h6 | Engine |
| panov-endgame | Panov Attack: 6.Nf3 Bg4 endgame | 12...Ke7 | Wikibooks |
| panov-gunderam | Panov Attack: 5.c5 | 5...b6 | Engine (all texts AI-written) |
| fantasy-castles | Fantasy Variation: 7.O-O | 8...Qb6+ | Engine |
| fantasy-c3 | Fantasy Variation: 7.c3 | 7...Bd6 | Engine |
| rasa-studier | Rasa-Studier Gambit: 4.f3 | 4...exf3 | Engine (all texts AI-written) |
| von-hennig | Von Hennig Gambit: 4.Bc4 | 4...Nf6 | Engine |
| two-knights | Two Knights Attack | 4...Bxf3 | Lichess |
| goldman | Goldman Variation: 3.Qf3 | 3...dxe4 | Engine |
| apocalypse | Apocalypse Attack: 4.Ne5 | 4...e6 | Engine |
| breyer | King's Indian Attack set-up: 2.d3 | 8...a5 | Engine |
| accelerated-panov | Accelerated Panov: 2.c4 | 5...Nbd7 | Engine |

Texts: 94 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 78 AI-written
(course summary not counted). 4 lines have AI-written texts only.
Mistakes listed: 2, each losing more than 80 cp in the engine check.
Engine check: 177 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

Sourced course moves that lose 35 cp or more (the limit for a flag is 80 cp):

- `martian-gambit`: 5...Bg6 loses 53 cp against e6.
- `advance-tal`: 6...Bxd3 loses 48 cp against Qxd4.
- `breyer`: 3...g6 loses 40 cp against e5.

## Left out

26 of the 51 candidate lines were cut to keep the course at 25, mostly rare second moves for
White.
