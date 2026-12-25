# Course report: ruy-lopez-white

Written in Phase 9 (2026-12-25). Engine results: [../engine/ruy-lopez-white.md](../engine/ruy-lopez-white.md).

**25 lines** (1 main, 24 side). About the target of 25.

White plays 4.Ba4 against 3...a6 and castles next. Against the Closed Variation White uses c3
and h3 before d4, and allows the Marshall Attack. Against the Berlin White castles and plays
5.d4.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

17 of the 25 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| closed-panov (main) | Closed, Chigorin Defence: 12...cxd4 (Panov System) | 13.cxd4 | Lichess |
| closed-yugoslav | Closed, Chigorin Defence: 12...Bd7 (Yugoslav System) | 15.Bd2 | Engine (all texts AI-written) |
| closed-breyer | Closed, Breyer Defence: 9...Nb8 | 13.d5 | Engine (all texts AI-written) |
| closed-zaitsev | Closed, Flohr-Zaitsev System: 9...Bb7 | 13.Bc2 | Engine |
| closed-karpov | Closed, Karpov Variation: 9...Nd7 | 10.d4 | Engine (all texts AI-written) |
| closed-kholmov | Closed, Kholmov Variation: 9...Be6 | 10.d4 | Engine (all texts AI-written) |
| closed-gajewski | Closed, Gajewski Gambit: 10...d5 | 11.d4 | Engine (all texts AI-written) |
| marshall-main | Marshall Attack: 11...c6 | 16.Qf1 | Engine |
| marshall-steiner | Marshall Attack, Steiner Variation: 9...e4 | 10.dxc6 | Engine |
| open-berlin | Open, 9.c3 Nc5 | 10.Bc2 | Engine |
| open-dilworth | Open, Dilworth Variation: 11...Nxf2 | 12.Rxf2 | Engine |
| open-tarrasch-trap | Open, Tarrasch Trap: 9...Be7 10.Re1 O-O 11.Nd4 Qd7 | 13.Rxe4 | Lichess (all texts AI-written) |
| open-riga | Open, Riga Variation: 6...exd4 | 15.Be3 | Engine |
| arkhangelsk | Arkhangelsk Variation: 6...Bb7 | 7.d3 | Engine |
| neo-arkhangelsk | Neo-Arkhangelsk Variation: 6...Bc5 | 7.c3 | Engine |
| moller | Møller Defence: 5...Bc5 | 6.c3 | Engine |
| steinitz-deferred | Steinitz Deferred: 5...d6 6.Bxc6+ | 10.Nc3 | Lichess (all texts AI-written) |
| siesta | Modern Steinitz, Siesta Variation: 5...f5 | 7.O-O | Lichess |
| berlin-wall | Berlin Defence, Berlin Wall | 10.h3 | Engine |
| berlin-rio | Berlin Defence, Rio de Janeiro Variation | 14.Be3 | Engine |
| berlin-classical | Berlin Defence: 4...Bc5 | 7.Bg5 | Lichess |
| steinitz-old | Old Steinitz Defence: 3...d6 | 6.Bxc6 | Lichess |
| bird | Bird's Defence: 3...Nd4 | 5.Bc4 | Wikibooks |
| schliemann | Schliemann Defence: 3...f5 | 11.f4 | Wikibooks |
| cozio | Cozio Defence: 3...Nge7 | 5.d4 | Engine (all texts AI-written) |

Texts: 68 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 116 AI-written
(course summary not counted). 8 lines have AI-written texts only.
Mistakes listed: 2, each losing more than 80 cp in the engine check.
Engine check: 262 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

Sourced course moves that lose 35 cp or more (the limit for a flag is 80 cp):

- `closed-yugoslav`: 14.Ne3 loses 53 cp against d5.

## Left out

The sources hold many more lines (90 candidates with this repertoire). These were cut to keep
the course at 25, mostly deeper branches of the Closed and Open Variations and rare third moves.
