# Course report: london-system-white

Written in Phase 6 (2026-12-25). Engine results: [../engine/london-system-white.md](../engine/london-system-white.md).

**11 lines** (1 main, 10 side). **Below the minimum of 15.** The Lichess table and the Wikibooks page tree
hold few London lines that go beyond Bf4, and none were padded.

White plays 1.d4, 2.Nf3 (or 2.Bf4 against the Dutch and 1...c6), Bf4 and e3, with one
White move per position.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

8 of the 11 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| main-c5-nc6 (main) | Main line: 1...d5 and ...c5, ...Nc6 | 6.c3 | Lichess |
| d5-e6 | 1...d5 and ...e6 | 4.e3 | Engine (all texts AI-written) |
| poisoned-pawn-qb6 | ...c5 and ...Qb6: 5.Nc3 | 5.Nc3 | Lichess |
| indian-e6 | 1...Nf6 and ...e6 | 3.Bf4 | Lichess |
| kings-indian-setup | Against the ...g6 set-up: 5.Be2 | 6.h3 | Engine |
| pterodactyl | Modern: 1...g6 and ...c5 | 6.Bd2 | Engine (all texts AI-written) |
| dutch-e6 | Against the Dutch: 1...f5 | 3.e3 | Engine |
| c6-d6 | 1...c6 and ...d6 | 3.Nd2 | Engine |
| indian-early-c5 | 1...Nf6 and early ...c5 | 3.d5 | Engine (all texts AI-written) |
| indian-b5 | 1...Nf6 and ...b5 | 3.e4 | Engine (all texts AI-written) |
| d5-early-c5 | 1...d5 and early ...c5 | 3.c4 | Engine (all texts AI-written) |

Texts: 19 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 52 AI-written.
5 lines have AI-written texts only. No mistakes are listed.
Engine check: 45 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

- **2...c5 lines (`indian-early-c5`, `d5-early-c5`):** the engine leaves the London and plays
  3.d5 and 3.c4. The texts say so. No source gives a London answer in these positions.
- **Modern with ...c5 (`pterodactyl`):** the engine prefers an early e4 to 2.Nf3 and 3.Bf4
  (35 and 37 cp). Both are normal London moves and stay under the limit.
- **1...c6 2.Bf4 d6:** Wikibooks gives 3.e4 or 3.Nc3; the engine move is 3.Nd2.

## Left out

- The 2.Bf4 move orders after 1...Nf6 and 1...d5: Wikibooks has pages for them (up to 6.Ngf3), but the
  course plays 2.Nf3 there and a position can have only one White move.
- 1...d5 2.Nf3 c6: a sourced row exists, but the engine's answer 3.c4 turns it into a Slav, so it
  teaches nothing about the London.
- The main tabiya after 1...d5 2.Nf3 Nf6 3.Bf4 c5 4.e3 Nc6 5.Nbd2 e6 6.c3: Black's later choices
  (...Bd6, ...Be7, ...Qb6) have no page title or row in this move order.
