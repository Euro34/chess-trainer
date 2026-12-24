# Course report: italian-game-black

Written in Phase 6 (2026-12-24). Engine results: [../engine/italian-game-black.md](../engine/italian-game-black.md).

**23 lines** (1 main, 22 side). The target of about 25 is not reached, but the minimum of 15
is. No more lines fit this repertoire with a source for every move. None were padded.

The repertoire is fixed at one Black move per position: 3...Bc5 against 3.Bc4, 4...Nf6 against
4.c3, 4.d3, 4.O-O and 4.Nc3, and the Evans Gambit accepted with 5...Ba5. Lines differ in
White's choices. A line counts only if a Lichess opening row or a Wikibooks page title lists
exactly its moves in that order. The theory tables inside Wikibooks pages were used for
explanations only, never as move sources.

Every line ends on Black's move. Where no source lists Black's answer to White's last move,
the line ends with Stockfish's best move (source `stockfish`; marked in the app as the engine's
choice and confirmed by the engine check). That applies to 17 of the 23 lines.

| Line | White's choice | Ends after | Final move from |
|---|---|---|---|
| giuoco-pianissimo (main) | 4.c3 Nf6 5.d3 d6 6.O-O O-O 7.Re1 | 9...h6 | Engine |
| pianissimo-nbd2 | 6.Nbd2 | 7...a6 | Engine |
| pianissimo-a4 | 7.a4 | 7...a5 | Lichess |
| pianissimo-b4 | 6.b4 | 6...Bb6 | Engine |
| birds-attack | 5.b4 | 5...Be7 | Engine |
| center-attack-bd2 | 5.d4 exd4 6.cxd4 Bb4+ 7.Bd2 | 9...Kxf7 | Lichess (Wikibooks agrees up to here) |
| cracow-variation | 7.Kf1 | 7...Nxe4 | Engine; listed mistake 7...d6 |
| greco-gambit-steinitz | 7.Nc3 Nxe4 8.O-O Bxc3 9.bxc3 | 10...dxc4 | Engine |
| moller-attack | 9.d5 | 14...Kxh7 | Engine (all texts AI-written) |
| moller-bayonet | 12.g4 | 12...h6 | Engine (all texts AI-written) |
| walbrodt-baird-gambit | 6.O-O | 6...Nxe4 | Engine (agrees with Wikibooks) |
| dubov-gambit | 6.b4 | 6...Bb6 | Wikibooks |
| greco-modern-e5 | 6.e5 | 8...Bb4+ | Lichess |
| evans-gambit-lasker | 4.b4, 6.O-O | 7...Bb6 | Lichess |
| evans-gambit-tartakower | 6.d4 d6 7.Qb3 | 11...Nxb3 | Engine |
| evans-gambit-sokolsky | 7.Bg5 | 7...Nge7 | Engine |
| giuoco-pianissimo-canal | 4.d3 Nf6 5.Nc3 d6 6.Bg5 | 6...Na5 | Engine |
| four-knights-italian | 4.Nc3 | 6...h6 | Engine (all texts AI-written) |
| castle-first-pianissimo | 4.O-O, 5.d3 | 6...O-O | Lichess (transposes to the main line) |
| albin-gambit | 4.O-O Nf6 5.c3 | 5...Nxe4 | Engine (all texts AI-written) |
| deutz-gambit | 4.O-O Nf6 5.d4 | 5...Bxd4 | Engine (agrees with Wikibooks); listed mistake 5...Nxd4 |
| italian-gambit | 4.d4 | 5...Nxd4 | Engine (agrees with Wikibooks) |
| jerome-gambit | 4.Bxf7+ | 6...Kf8 | Engine; listed mistakes 6...Kf6, 6...Ke7 |

Texts: 73 sourced (Wikibooks, permanent revision links, retrieved 2026-12-24), 78 AI-written.
Engine check: 179 moves, 0 flagged. All 17 engine moves are confirmed as the engine's best,
and the four listed mistakes lose 111 to 660 cp. The smallest is 5...Nxd4 in the Deutz Gambit
(111 cp), close to the 80 cp threshold.

## Where the engine and Wikibooks differ

- **7.Kf1 (Cracow):** Wikibooks calls 7...d5 the strongest reply. At the content-check settings
  Stockfish prefers 7...Nxe4, which Wikibooks also describes as winning a free pawn. The line
  keeps the engine move; the sourced plan text gives the 7...d5 idea.
- **6.Bg5 (Canal):** Wikibooks gives 6...h6 7.Bxf6 Qxf6 8.Nd5 Qd8. Stockfish prefers 6...Na5.
  The line keeps the engine move; the sourced plan text gives the 6...h6 line.
- **5.b4 (Bird's Attack):** the Wikibooks theory table plays 5...Bb6; Stockfish prefers
  5...Be7. No text mentions the table move.
- **7.Bd2 (centre attack):** the Lichess row continues 10.Qb3+ d5 11.Ne5+ Kf6, but 11...Kf6
  loses 86 cp, and Wikibooks plays 10...Kf8 instead. The line stops at 9...Kxf7, where both
  sources agree; the summary gives Wikibooks' 10...Kf8 continuation.

## Left out for lack of a source

White replies with no source in this course's move order (no explorer data was used, so this
list is not ranked by popularity):

- After 4.c3 Nf6 5.d3 d6 6.O-O O-O: White's 7th moves other than 7.Re1 and 7.a4 (for example
  7.h3, 7.Bb3, 7.Nbd2).
- After 4.c3 Nf6: 5.Qb3 and 5.Ng5.
- After 4.Nc3 Nf6: 5.Nxe5 (the fork trick) and 5.d3.
- In the Evans Gambit: 6.d4 d6 7.O-O, and White's fifth moves other than 5.c3.
- After 4.O-O Nf6: 5.Re1.
- After 4.c3 Nf6 5.d4 exd4 6.cxd4 Bb4+ 7.Bd2: the 7...Bxd2+ choice is not trained; the
  course plays 7...Nxe4 (both are named by Wikibooks).

Some of these orders reach course positions by transposition (for example 4.d3 Nf6 5.c3 is
the main line after 5.c3, and 4.Nc3 Nf6 5.d3 is the Canal line after 5.Nc3), and the app judges
moves by position. A line is still entered by its own moves, because the app plays White.
