# Course report: vienna-game-white

Written in Phase 9 (2026-12-25). Engine results: [../engine/vienna-game-white.md](../engine/vienna-game-white.md).

**10 lines** (1 main, 9 side). Below the minimum of 15: the sources hold no more lines for this repertoire. The owner accepted
this exception. Not padded.

White plays 2.Nc3 and 3.Bc4 and keeps f4 for later. After 3...Nxe4 White plays 4.Qh5 and 5.Bb3.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

4 of the 10 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| alekhine (main) | 3...Nxe4 4.Qh5 Nd6 5.Bb3 Be7 | 7.Nxe5 | Lichess |
| frankenstein-dracula | Frankenstein-Dracula Variation: 5...Nc6 | 11.d3 | Engine |
| spielmann | 2...Nf6 3.Bc4 Bc5 | 4.d3 | Lichess (all texts AI-written) |
| reversed-spanish | 2...Nf6 3.Bc4 Bb4 | 4.Bb3 | Engine |
| hromadka | 2...Nc6 3.Bc4 Nf6 4.d3 Bb4 5.Ne2 | 5.Ne2 | Lichess |
| meitner-mieses | 2...Nc6 3.Bc4 Bc5 4.Qg4 Qf6 | 5.Nd5 | Lichess |
| bishop-c5 | 2...Bc5 | 3.Nf3 | Engine |
| omaha-gambit | Omaha Gambit: 2...d6 3.f4 | 3.f4 | Lichess |
| zhuravlev | 2...Bb4 3.d4 | 3.d4 | Wikibooks |
| early-f5 | 2...f5 | 3.exf5 | Engine |

Texts: 41 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 28 AI-written
(course summary not counted). 1 lines have AI-written texts only.
Mistakes listed: 0.
Engine check: 48 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

Sourced course moves that lose 35 cp or more (the limit for a flag is 80 cp):

- `omaha-gambit`: 3.f4 loses 55 cp against d4.

Against 2...Bc5 the sourced Giraffe Attack (3.Qg4) was replaced by the engine's 3.Nf3, because 3.Qg4
loses 90 cp and is not a known gambit. Wikibooks recommends 3.Nf3 as well.

## Left out

1 of the 11 candidate lines was left out: 2...Nf6 3.Bc4 Nc6. It reaches a position that
`hromadka` already trains, where the engine would add a second White move (4.Nf3 instead of
4.d3). The answers to 2...Bc5, 2...d6, 2...Bb4 and 2...f5 are the same as in
`vienna-gambit-white`, so that each course is complete on its own.
