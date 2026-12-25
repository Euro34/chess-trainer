# Course report: sicilian-defense-black

Written in Phase 6 (2026-12-25). Engine results: [../engine/sicilian-defense-black.md](../engine/sicilian-defense-black.md).

**28 lines** (1 main, 27 side). Above the target of about 25.

Black plays the Najdorf (2...d6 and 5...a6) against the Open Sicilian: 6...e6 against 6.Bg5, 6.Bc4,
6.f4 and 6.h3, and 6...e5 against the other sixth moves.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

16 of the 28 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| najdorf-main (main) | Najdorf: 6.Bg5 e6 7.f4 Be7 | 9...Nbd7 | Lichess |
| najdorf-qf3 | Najdorf: 6.Bg5 e6 7.Qf3 | 7...Nbd7 | Engine |
| english-attack-f3 | Najdorf, English Attack: 6.Be3 e5 7.Nb3 Be6 8.f3 | 8...Be7 | Engine |
| english-attack-h3 | Najdorf, English Attack: 8.h3 | 8...Be7 | Engine |
| najdorf-be2 | Najdorf, Opocensky: 6.Be2 e5 | 8...O-O | Lichess |
| najdorf-bc4 | Najdorf, Fischer-Sozin: 6.Bc4 e6 7.Bb3 b5 | 7...b5 | Lichess |
| najdorf-f4 | Najdorf, Amsterdam: 6.f4 e6 | 8...Nc6 | Lichess (all texts AI-written) |
| najdorf-g3 | Najdorf, Zagreb: 6.g3 | 6...e5 | Engine (all texts AI-written) |
| najdorf-h3 | Najdorf, Adams Attack: 6.h3 | 6...e6 | Engine (all texts AI-written) |
| najdorf-rg1 | Najdorf, Freak Attack: 6.Rg1 | 6...e5 | Engine |
| prins-f3 | Prins Variation: 5.f3 e5 6.Bb5+ | 6...Bd7 | Engine |
| chekhover | Chekhover Variation: 4.Qxd4 Nc6 5.Bb5 Qd7 | 5...Qd7 | Lichess |
| delayed-morra | Tartakower Gambit: 4.c3 | 4...dxc3 | Engine |
| moscow-castles | Moscow Variation: 5.O-O Nc6 6.c3 | 7...Nxe4 | Engine |
| moscow-c4 | Moscow Variation: 5.c4 | 5...g6 | Engine |
| delayed-alapin | Delayed Alapin: 3.c3 Nf6 4.Be2 | 9...Nd8 | Engine |
| alapin-d4 | Alapin: 2.c3 Nf6 3.e5 Nd5 4.d4 | 4...cxd4 | Lichess |
| alapin-stoltz | Alapin, Stoltz Attack: 4.Nf3 Nc6 5.Bc4 | 8...g5 | Lichess |
| closed-f4 | Closed Sicilian: 6.f4 e5 | 6...e5 | Lichess |
| closed-nge2 | Closed Sicilian: 6.Nge2 e5 | 6...e5 | Lichess |
| closed-be3 | Closed Sicilian: 6.Be3 | 6...Rb8 | Engine |
| grand-prix | Grand Prix Attack: 5.Bc4 e6 6.f5 | 6...gxf5 | Engine |
| smith-morra | Smith-Morra Gambit accepted | 7...Nf6 | Lichess |
| center-qxd4 | 2.d4 cxd4 3.Qxd4 | 5...Nxe4 | Engine |
| wing-gambit | Wing Gambit: 2.b4 cxb4 3.a3 d5 | 7...Qe6 | Lichess |
| mcdonnell-f4 | McDonnell Attack: 2.f4 d5 | 3...Nf6 | Lichess |
| bowdler-bc4 | Bowdler Attack: 2.Bc4 | 2...e6 | Engine |
| snyder-b3 | Czerniak Attack: 2.b3 | 2...g6 | Engine |

Texts: 84 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 115 AI-written.
3 lines have AI-written texts only. 2 mistakes are listed, each named on the matching Wikibooks page and losing more than 80 cp.
Engine check: 175 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

- **Closed Sicilian, Botvinnik set-up (`closed-f4`):** 6...e5 loses 53 cp against 6...e6. Kept as
  a sourced, well-known plan under the limit.
- **Delayed Alapin (`delayed-alapin`):** 4...Nc6 loses 40 cp against 4...Bd7. At the end Black is
  a pawn up, but the engine still prefers White by 61 cp; the text says so.
- **Czerniak Attack (2.b3):** Wikibooks calls 2...Nc6 the main continuation; the engine move is 2...g6.

## Left out

- Sourced lines cut to keep the course near its target size: Najdorf 6.Bd3 and 5.Bc4 (Ginsberg
  Gambit).
