# Course report: kings-gambit-white

Written in Phase 9 (2026-12-25). Engine results: [../engine/kings-gambit-white.md](../engine/kings-gambit-white.md).

**25 lines** (1 main, 24 side). About the target of 25.

White plays 3.Nf3 in the accepted lines and 4.h4 against 3...g5 (the Kieseritzky Gambit).
Against 2...d5 White takes with 3.exd5.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

18 of the 25 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| kieseritzky-main (main) | Kieseritzky Gambit: 5...Nf6 6.Bc4 d5 7.exd5 Bg7 | 8.O-O | Engine |
| kieseritzky-anderssen | Kieseritzky Gambit, Anderssen Defence: 7...Bd6 | 9.O-O | Engine (all texts AI-written) |
| kieseritzky-brentano | Kieseritzky Gambit, Brentano Defence: 5...d5 | 8.Nd2 | Lichess (all texts AI-written) |
| kieseritzky-kolisch | Kieseritzky Gambit, Kolisch Defence: 5...d6 | 7.d4 | Engine |
| kieseritzky-neumann | Kieseritzky Gambit, Neumann Defence: 5...Nc6 | 6.d4 | Engine (all texts AI-written) |
| kieseritzky-paulsen | Kieseritzky Gambit, Paulsen Defence: 5...Bg7 | 6.d4 | Engine (all texts AI-written) |
| kieseritzky-salvio | Kieseritzky Gambit, Salvio Defence: 5...Qe7 | 7.Bc4 | Lichess (all texts AI-written) |
| abbazia | Abbazia Defence: 3...d5 | 8.Nc3 | Engine |
| cunningham-nf6 | Cunningham Defence: 3...Be7 4.Bc4 Nf6 | 5.e5 | Engine |
| cunningham-bh4 | Cunningham Defence: 4...Bh4+ | 5.Kf1 | Engine |
| fischer-g5 | Fischer Defence: 3...d6 4.d4 g5 | 5.Nc3 | Engine |
| fischer-nf6 | Fischer Defence: 3...d6 4.d4 Nf6 | 5.Nc3 | Engine (all texts AI-written) |
| bonsch-osmolovsky | Bonsch-Osmolovsky Variation: 3...Ne7 | 4.d4 | Engine (all texts AI-written) |
| gianutio | Gianutio Countergambit: 3...f5 | 4.exf5 | Engine (all texts AI-written) |
| philidor-gambit | 3...h6, Philidor Gambit | 7.Qd3 | Lichess |
| accepted-bc5 | Accepted: 3...Bc5 | 4.d4 | Engine |
| classical-euwe | Classical Declined: 4.c3 Bg4 (Euwe Attack) | 6.Qa4+ | Lichess |
| classical-reti | Classical Declined: 4.c3 f5 | 7.Bc4 | Lichess (all texts AI-written) |
| falkbeer | Falkbeer Countergambit: 7...Bf5 | 8.Nc3 | Engine |
| falkbeer-alapin | Falkbeer Countergambit: 7...Bf2+ | 9.Nfd2 | Lichess (all texts AI-written) |
| modern-transfer | 2...d5 3.exd5 exf4 | 4.Nf3 | Engine |
| pickler | 2...d5 3.exd5 c6 | 4.Qe2 | Engine |
| keene | Keene Defence: 2...Qh4+ | 4.Nc3 | Engine (all texts AI-written) |
| norwalde | Norwalde Variation: 2...Qf6 | 5.Bc4 | Lichess (all texts AI-written) |
| petrov-declined | Declined: 2...Nf6 | 3.fxe5 | Engine (all texts AI-written) |

Texts: 35 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 116 AI-written
(course summary not counted). 13 lines have AI-written texts only.
Mistakes listed: 1, losing more than 80 cp in the engine check.
Engine check: 152 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

Sourced course moves that lose 35 cp or more (the limit for a flag is 80 cp):

- `kieseritzky-main`: 2.f4 loses 72 cp against Nf3.
- `abbazia`: 5.Bb5+ loses 43 cp against c4.

The King's Gambit gives up a pawn and weakens the king. No move was flagged, but after eight of
the lines the engine prefers Black by about 0.2 to 0.8 pawns. The course summary states this
price, and the texts of the worst lines say that the engine prefers Black.

## Left out

16 of the 41 candidate lines were cut, mostly rare second and third moves for Black, such as the
Panteldakis Countergambit (2...f5). The Schallopp Defence (3...Nf6 4.e5 Nh5 5.g4) was left out
because the sourced 5.g4 was already close to the 80 cp limit in a shorter test search.
