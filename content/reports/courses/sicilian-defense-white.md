# Course report: sicilian-defense-white

Written in Phase 6 (2026-12-25). Engine results: [../engine/sicilian-defense-white.md](../engine/sicilian-defense-white.md).

**29 lines** (1 main, 28 side). Above the target of about 25.

White plays 2.Nf3 and 3.d4: the English Attack against the Najdorf, the Yugoslav Attack against the
Dragon, the Richter-Rauzer against the Classical and the Keres Attack against the Scheveningen.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

21 of the 29 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| najdorf-english-be6 (main) | Najdorf, English Attack: 6.Be3 e5 7.Nb3 Be6 8.f3 | 8.f3 | Lichess |
| najdorf-english-e6 | Najdorf, English Attack: 6...e6 7.f3 | 7.f3 | Lichess |
| najdorf-ng4 | Najdorf, Anti-English: 6...Ng4 | 7.Bc1 | Engine |
| dragon-soltis | Dragon, Yugoslav Attack: 10...Qa5 (Soltis) | 13.g4 | Engine |
| dragon-topalov | Dragon, Yugoslav Attack: 10...Rc8 11.Bb3 Nxd4 | 12.Bxd4 | Lichess |
| classical-rauzer-be7 | Classical, Richter-Rauzer: 7.Qd2 Be7 | 10.Qxd4 | Lichess |
| classical-rauzer-a6 | Classical, Richter-Rauzer: 7...a6 8.O-O-O Bd7 | 11.Bxf6 | Lichess |
| classical-rauzer-qb6 | Classical, Richter-Rauzer: 7...Qb6 | 8.Nb3 | Engine (all texts AI-written) |
| kupreichik | Kupreichik Variation: 5...Bd7 | 6.f3 | Engine (all texts AI-written) |
| scheveningen-keres | Scheveningen, Keres Attack: 6.g4 h6 | 7.Rg1 | Engine |
| venice-e5 | 5...e5 6.Bb5+ Nbd7 | 7.Nf5 | Engine |
| anti-qxd4 | 3...Nf6 4.dxc5 Nxe4 | 5.cxd6 | Engine |
| sveshnikov | Sveshnikov: 8...b5 9.Nd5 | 9.Nd5 | Lichess |
| sveshnikov-bird | Lasker-Pelikan, Bird Variation: 8...Be6 | 9.Nc4 | Engine (all texts AI-written) |
| kalashnikov | Kalashnikov: 4...e5 5.Nb5 d6 | 6.c4 | Engine |
| maroczy-breyer | Accelerated Dragon, Maroczy Bind: 7...Ng4 | 8.Qxg4 | Engine |
| godiva-qb6 | 4...Qb6 | 5.Nb3 | Engine (all texts AI-written) |
| nimzo-american | 4...d5 | 5.exd5 | Engine |
| taimanov | Taimanov: 5...Qc7 6.Be3 a6 7.Be2 | 7.Be2 | Lichess |
| four-knights-d6 | Four Knights: 6.Ndb5 d6 | 7.Bf4 | Engine |
| four-knights-bb4 | Four Knights: 6.Ndb5 Bb4 | 7.Bf4 | Engine (all texts AI-written) |
| kan-bc5 | Kan: 5.Bd3 Bc5 | 6.Nb3 | Engine |
| pin-variation | Pin Variation: 5...Bb4 6.e5 | 6.e5 | Lichess |
| kveinis-qb6 | Kveinis Variation: 4...Qb6 | 5.Be3 | Engine |
| okelly | O'Kelly Variation: 2...a6 3.c3 Nf6 | 4.e5 | Engine |
| nimzowitsch | Nimzowitsch Variation: 2...Nf6 3.e5 | 7.dxc5 | Engine |
| hyper-pterodactyl | Hyperaccelerated Dragon: 3.d4 Bg7 4.dxc5 | 7.Bd2 | Engine |
| early-e5 | Jalalabad Variation: 2...e5 | 3.Nxe5 | Engine |
| early-b6 | Katalimov Variation: 2...b6 | 3.d4 | Engine |

Texts: 78 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 127 AI-written.
5 lines have AI-written texts only. 2 mistakes are listed, each named on the matching Wikibooks page and losing more than 80 cp.
Engine check: 209 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

- **Najdorf 6...Ng4:** the engine move is 7.Bc1, which can lead to a repetition. The text says so and
  names 7.Bg5 as the usual move. This is the weakest engine ending in the course for a player who
  wants to win.
- **Kalashnikov:** Wikibooks calls 6.N1c3 the most common; the engine move is 6.c4.
- **4...d5:** Wikibooks recommends 5.Bb5; the engine move is 5.exd5. The text names both.
- **Hyperaccelerated Dragon, 3...Bg7 4.dxc5 Qa5+:** 5.Nc3 loses 56 cp against 5.c3. Kept.
- **Keres Attack with 6...h6:** Wikibooks lists 7.g5, 7.h4, 7.h3 and 7.f3; the engine move is 7.Rg1.

## Left out

- Sourced lines cut to keep the course near its target size: the Najdorf with 7...Be7, the Dragon with
  10...Rb8, the Gurgenidze Variation, the Kan with 5...Nf6, 4...Bc5 and 3...d5 after 2...e6, and
  2...a6 3.c3 d5.
- The Rossolimo, Moscow, Alapin and Closed systems for White: the course trains the Open Sicilian.
