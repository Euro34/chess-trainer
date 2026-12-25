# Course report: queens-gambit-white

Written in Phase 6 (2026-12-25). Engine results: [../engine/queens-gambit-white.md](../engine/queens-gambit-white.md).

**28 lines** (1 main, 27 side). Above the target of about 25.

White plays 2.c4 and 3.Nc3 against 2...e6, 3.Nf3 against the Slav and the Accepted, and one White
move per position throughout.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

21 of the 28 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| orthodox-classical (main) | Declined, Orthodox Defence: 6...Nbd7 7.Rc1 | 15.f4 | Engine |
| orthodox-h6-c5 | Orthodox Defence: 7.Rc1 h6 8.Bh4 c5 | 9.cxd5 | Engine (all texts AI-written) |
| tartakower | Tartakower Defence: 7...b6 | 12.Bd3 | Engine |
| lasker-defence | Lasker Defence: 7...Ne4 | 10.bxc3 | Lichess |
| cambridge-springs | Cambridge Springs: 4...Nbd7 5.e3 c6 6.Nf3 Qa5 | 9.Bh4 | Lichess |
| manhattan | Manhattan Variation: 5...Bb4 | 6.cxd5 | Engine (all texts AI-written) |
| tarrasch-classical | Tarrasch Defence: 9.Bg5 cxd4 | 12.Rc1 | Lichess |
| tarrasch-dubov | Tarrasch Defence, Dubov: 7...cxd4 8.Nxd4 Bc5 | 9.Nb3 | Engine |
| tarrasch-swedish | Tarrasch Defence, Swedish: 6...c4 | 7.Bg2 | Engine |
| schara-gambit | Schara Gambit: 4...cxd4 | 8.Qxd8+ | Engine |
| noteboom | Noteboom Variation: 3...c6 4.Nf3 dxc4 | 7.bxc3 | Lichess |
| slav-dutch | Slav Defence, main line: 5.a4 Bf5 6.e3 | 11.Bd3 | Wikibooks |
| slav-steiner | Slav, Steiner Variation: 5...Bg4 | 6.Ne5 | Engine |
| slav-smyslov | Slav, Smyslov Variation: 5...Na6 | 6.e4 | Engine |
| slav-chebanenko | Chebanenko Slav: 4...a6 5.c5 | 5.c5 | Lichess |
| slav-schlechter | Slav, Schlechter Variation: 4...g6 | 5.h3 | Engine |
| slav-bf5 | Slav: 4...Bf5 | 5.cxd5 | Engine |
| semi-slav-meran | Semi-Slav, Meran: 8...a6 9.e4 c5 10.e5 | 12.Nxe5 | Engine |
| semi-slav-lundin | Semi-Slav, Meran: 8...b4 | 9.Ne4 | Engine |
| qga-classical | Accepted, main line: 6...a6 7.Qe2 | 11.e4 | Engine |
| qga-bg4 | Accepted: 4...Bg4 | 5.Bxc4 | Engine |
| qga-alatortsev | Accepted, Alekhine Defence: 3...a6 4.e3 Bg4 5.Bxc4 e6 6.d5 | 6.d5 | Lichess (all texts AI-written) |
| qga-b5 | Accepted, Slav Gambit: 3...b5 | 4.a4 | Engine |
| albin-bg4 | Albin Countergambit: 5.g3 Bg4 | 6.Bg2 | Engine |
| chigorin | Chigorin Defence: 3.Nc3 dxc4 4.Nf3 Nf6 | 5.e4 | Engine |
| baltic | Baltic Defence: 3.cxd5 Bxb1 4.Qa4+ | 6.Rxb1 | Engine |
| marshall-defence | Marshall Defence, Tan Gambit: 2...Nf6 3.cxd5 c6 | 4.dxc6 | Engine |
| austrian-defence | Austrian Defence, Gusev Countergambit: 3.cxd5 Nf6 | 4.e4 | Engine |

Texts: 111 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 119 AI-written.
3 lines have AI-written texts only. 1 mistake is listed, each named on the matching Wikibooks page and losing more than 80 cp.
Engine check: 216 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

- **Noteboom:** the Lichess row continues 7...b5 8.axb5, but the engine puts 8.axb5 at 91 cp worse
  than 8.Nd2. That would be flagged, so the line ends after 7.bxc3.
- **Alekhine Defence of the Accepted (`qga-alatortsev`):** 6.d5 loses 39 cp against 6.h3. Kept.
- **Schlechter Slav:** Wikibooks gives 5.cxd5, 5.Bf4, 5.Bg5 and 5.e3; the engine move is 5.h3.
- **Albin, Lasker Trap (4.e3):** loses 77 cp, just under the 80 cp limit, so it is described in a
  note and not listed as a mistake.

## Left out

- Sourced lines cut to keep the course near its target size: Albin 5...Be6, Accepted 4...g6 and
  6...cxd4, the Canal Variation (4...c5), the Tarrasch with 9...c4, and the Chigorin 3...e5.
- White's Exchange Variation and 5.Bf4 systems are not trained: the course plays Bg5.
