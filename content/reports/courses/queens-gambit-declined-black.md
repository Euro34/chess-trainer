# Course report: queens-gambit-declined-black

Written in Phase 6 (2026-12-25). Engine results: [../engine/queens-gambit-declined-black.md](../engine/queens-gambit-declined-black.md).

**15 lines** (1 main, 14 side). This is exactly the minimum of 15 and well short of the target
of about 25. No more lines fit this repertoire with a source for every move. None were padded.

The repertoire is fixed at one Black move per position: 3...Nf6 against 3.Nc3, 3.Nf3 and
(after 3.g3) 3...dxc4; the Orthodox Defence with ...Be7, ...O-O and 6...Nbd7 against 4.Bg5;
...Be7 against 4.Nf3 and 4.e3; 4...exd5 and 5...c6 against the Exchange Variation. Lines
differ in White's choices. A line counts only if a Lichess opening row or a Wikibooks page
title lists exactly its moves in that order. Theory tables and page text were used for
explanations only, never as move sources.

Every line ends on Black's move. Where no source lists Black's answer to White's last move,
the line ends with Stockfish's best move (source `stockfish`; marked in the app as the engine's
choice and confirmed by the engine check). That applies to 9 of the 15 lines.

| Line | White's choice | Ends after | Final move from |
|---|---|---|---|
| orthodox-classical (main) | 3.Nc3 Nf6 4.Bg5 Be7 5.e3 O-O 6.Nf3 Nbd7 7.Rc1 | 14...Qxe5 | Lichess |
| orthodox-3nf3 | 3.Nf3, then 13.Qb1 | 13...a5 | Engine |
| orthodox-alekhine | 11.Ne4 | 11...Rd8 | Engine (all texts AI-written) |
| rubinstein-rd1 | 7.Qc2 c6 8.Rd1 | 8...a6 | Lichess |
| rubinstein-a3 | 8.a3 | 8...b6 | Engine |
| heral-variation | 5.Bxf6 | 5...Bxf6 | Engine (all texts AI-written) |
| exchange-reshevsky | 4.cxd5 exd5 5.Bg5 c6 6.e3 | 10...Nf8 | Lichess |
| exchange-qc2 | 6.Qc2 | 6...h6 | Engine |
| three-knights | 4.Nf3 Be7 5.e3 | 5...O-O | Lichess |
| harrwitz-attack | 5.Bf4 | 6...c6 | Lichess |
| harrwitz-4bf4 | 4.Bf4 | 4...c5 | Engine (all texts AI-written) |
| exchange-4e3 | 4.e3 Be7 5.cxd5 | 7...c6 | Lichess (all texts AI-written) |
| catalan | 3.Nf3 Nf6 4.g3 | 4...Bb4+ | Engine |
| catalan-3g3 | 3.g3 | 3...dxc4 | Engine (agrees with Wikibooks) |
| nf3-e3 | 3.Nf3 Nf6 4.e3 | 4...Be7 | Engine (all texts AI-written) |

Texts: 36 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 57 AI-written.
The share of AI-written text is higher than in the Italian courses because the Wikibooks tree
stops at 6...Nbd7: no page covers the Classical Variation's later moves, the Rubinstein Attack
or the Alekhine Variation. No mistakes are listed: neither source names a Black mistake in
these lines that loses at least 80 cp. Engine check: 108 moves, 0 flagged; all 9 engine moves are confirmed as the engine's best.

## Where the engine and the sources differ

- **6.Qc2 (Exchange Variation):** Wikibooks calls 6...Be7 the main move; Stockfish prefers
  6...h6. The line keeps the engine move; the sourced plan text gives 6...Be7 and the 6...Na6
  idea.
- **6.e3 in the Harrwitz Attack:** Wikibooks lists 6...c5, 6...Nbd7 and 6...b6. The course plays
  6...c6, the move in the Lichess row; it passes the engine check. The sourced plan text names
  the three Wikibooks moves.
- **5.Nf3 in the Orthodox Defence** is not a separate line. There Stockfish prefers 5...h6, but
  the same position arises in `orthodox-3nf3` (3.Nf3 Nf6 4.Nc3 Be7 5.Bg5), where the course
  plays 5...O-O. One position can have only one Black move, so 5.Nf3 is covered by that line
  through transposition.

## Left out for lack of a source

White replies with no source in this course's move order (no explorer data was used, so this
list is not ranked by popularity):

- After 6...Nbd7: 7.cxd5 and 7.Bd3 (the Botvinnik Variation). Wikibooks names them, but no page
  title or Lichess row gives Black's answer in this order.
- After 7.Rc1 c6: White's 8th moves other than 8.Bd3; after 8.Bd3 dxc4 9.Bxc4 Nd5: 10th moves
  other than 10.Bxe7.
- After 4.cxd5 exd5 5.Bg5 c6 6.e3 Be7: White's 7th moves other than 7.Bd3, such as 7.Qc2.
- 3.cxd5 (the early Exchange), 3.Bf4 and 3.e3: no page title or row in this move order.
- After 3.Nf3 Nf6: 4.Bg5 and 4.cxd5.
- The Lasker and Tartakower defences (6...h6) are not trained: the course plays 6...Nbd7.
