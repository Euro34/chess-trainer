# Course report: open-game-black

Written in Phase 9 (2026-12-25). Engine results: [../engine/open-game-black.md](../engine/open-game-black.md).

**25 lines** (1 main, 24 side). About the target of 25.

Black answers 1.e4 with 1...e5 and 2.Nf3 with 2...Nc6. Against the Ruy Lopez Black plays 3...a6
and the Chigorin Variation. The Italian Game (3.Bc4) is not included, because
`italian-game-black` already trains it.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

15 of the 25 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| ruy-closed-chigorin (main) | Ruy Lopez, Closed: Chigorin Defence | 13...Nc6 | Engine |
| ruy-noahs-ark | Ruy Lopez: Noah's Ark Trap | 10...c5 | Lichess |
| ruy-worrall | Ruy Lopez: Worrall Attack, 6.Qe2 | 7...d6 | Lichess |
| ruy-martinez | Ruy Lopez: 6.d3 | 6...b5 | Engine (all texts AI-written) |
| ruy-centre-attack | Ruy Lopez: Centre Attack, 6.d4 | 8...dxc3 | Lichess (all texts AI-written) |
| ruy-exchange-d4 | Ruy Lopez, Exchange: 5.d4 | 7...Bd7 | Lichess |
| ruy-exchange-castles | Ruy Lopez, Exchange: 5.O-O | 6...exd4 | Engine |
| ruy-exchange-nxe5 | Ruy Lopez, Exchange: 5.Nxe5 | 5...Qd4 | Engine |
| scotch-mieses | Scotch Game: Mieses Variation | 8...Nb6 | Engine |
| scotch-gambit-e5 | Scotch Gambit: 5.e5 | 5...d5 | Engine |
| scotch-gambit-castles | Scotch Gambit: 5.O-O | 11...Bb4 | Engine (all texts AI-written) |
| goring | Göring Gambit: 4.c3 | 5...Bb4 | Lichess |
| four-knights-scotch | Four Knights: Scotch Variation | 9...cxd5 | Engine |
| four-knights-spanish | Four Knights: Spanish Variation | 10...Qd6 | Lichess |
| four-knights-italian | Four Knights: 4.Bc4 Nxe4 | 4...Nxe4 | Wikibooks |
| halloween | Halloween Gambit: 4.Nxe5 | 8...d5 | Engine |
| ponziani | Ponziani Opening: 3.c3 d5 | 4...f6 | Lichess |
| kings-gambit-kieseritzky | King's Gambit: Kieseritzky Gambit | 6...d5 | Lichess |
| kings-gambit-muzio | King's Gambit: Double Muzio | 8...Kxf7 | Engine |
| vienna-gambit | Vienna Gambit: 3.f4 d5 | 6...Bb4 | Engine |
| vienna-bc4 | Vienna Game: 3.Bc4 Nxe4 | 5...Qe7 | Engine |
| urusov | Bishop's Opening: Urusov Gambit | 5...Nf6 | Engine |
| centre-game | Centre Game: 3.Qxd4 | 9...Ne5 | Engine |
| danish | Danish Gambit | 6...Bb4+ | Engine |
| wayward-queen | Wayward Queen: 2.Qh5 | 5...Nd4 | Wikibooks |

Texts: 100 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 105 AI-written
(course summary not counted). 3 lines have AI-written texts only.
Mistakes listed: 3, each losing more than 80 cp in the engine check.
Engine check: 184 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

No sourced course move loses 35 cp or more.

## Left out

The sources hold many more lines (143 candidates). These were cut to keep the course at 25, so
each opening gets only its most important lines.
