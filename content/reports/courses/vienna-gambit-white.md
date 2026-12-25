# Course report: vienna-gambit-white

Written in Phase 9 (2026-12-25). Engine results: [../engine/vienna-gambit-white.md](../engine/vienna-gambit-white.md).

**11 lines** (1 main, 10 side). Below the minimum of 15: the sources hold no more lines for this repertoire. The owner accepted
this exception. Not padded.

White plays 2.Nc3 and 3.f4 against both 2...Nf6 and 2...Nc6. After 3...d5 White takes on e5 and
continues 5.Nf3. Rarer second moves get the sourced reply, which is not always f4.

A line counts only if a Lichess opening row or a Wikibooks page title starts with exactly its
moves. Theory tables and page text were used for explanations only, never as move sources.
No explorer data was used, so the choice of lines is not ranked by popularity.

8 of the 11 lines end with Stockfish's best move, because no source lists the answer to the
opponent's last move (source `stockfish`; marked in the app as the engine's choice).

| Line | Name | Ends after | Final move from |
|---|---|---|---|
| breyer (main) | Vienna Gambit: 3...d5 4.fxe5 Nxe4 5.Nf3 Be7 | 6.Qe2 | Engine |
| kaufmann | Vienna Gambit, Kaufmann Variation: 5...Bg4 | 6.Qe2 | Lichess (all texts AI-written) |
| accepted | Vienna Gambit Accepted: 3...exf4 | 4.e5 | Engine |
| declined-nc6 | 2...Nf6 3.f4 Nc6 | 4.fxe5 | Engine |
| hamppe-cunningham | 2...Nc6 3.f4 exf4 4.Nf3 Be7 | 5.Bc4 | Engine |
| hamppe-allgaier | Hamppe-Allgaier Gambit, Alapin Variation: 6...d6 | 7.d4 | Engine |
| declined-bc5 | 2...Nc6 3.f4 Bc5 | 4.Nf3 | Engine (all texts AI-written) |
| omaha-gambit | Omaha Gambit: 2...d6 3.f4 | 3.f4 | Lichess |
| bishop-c5 | 2...Bc5 | 3.Nf3 | Engine |
| zhuravlev | 2...Bb4 3.d4 | 3.d4 | Wikibooks |
| early-f5 | 2...f5 | 3.exf5 | Engine |

Texts: 32 sourced (Wikibooks, permanent revision links, retrieved 2026-12-25), 31 AI-written
(course summary not counted). 2 lines have AI-written texts only.
Mistakes listed: 0.
Engine check: 48 moves, 0 flagged, 0 incomplete.

## Where the engine and the sources differ

Sourced course moves that lose 35 cp or more (the limit for a flag is 80 cp):

- `hamppe-cunningham`: 3.f4 loses 67 cp against Nf3.
- `hamppe-allgaier`: 5.h4 loses 65 cp against g3.
- `omaha-gambit`: 3.f4 loses 55 cp against d4.
- `breyer`: 3.f4 loses 35 cp against Nf3.

Against 2...Bc5 the sourced Giraffe Attack (3.Qg4) was replaced by the engine's 3.Nf3, because 3.Qg4
loses 90 cp and is not a known gambit. Wikibooks recommends 3.Nf3 as well.

In `hamppe-allgaier` the engine clearly prefers Black, and the text of the line says so.

## Left out

No candidate line was left out. With 2...Nc6 3.f4 exf4 4.Nf3 g5 the course plays 5.h4, so the
Pierce Gambit (5.d4) and the Hamppe-Muzio Gambit (5.Bc4) are not included, and neither is the
Steinitz Gambit (4.d4). The answers to 2...Bc5, 2...d6, 2...Bb4 and 2...f5 are the same as in
`vienna-game-white`, so that each course is complete on its own.
