# Course report: italian-game-white

Written in Phase 6 (2026-12-23). Engine results: [../engine/italian-game-white.md](../engine/italian-game-white.md).

**13 lines** (1 main, 12 side). The target of about 25 (at least 15) is not reached: no more
lines fit this repertoire with a source for every move. None were padded.

The repertoire is fixed at one White move per position: 3.Bc4, 4.c3 against 3...Bc5, 4.d3
against 3...Nf6 (decision 14). A line counts only if a Lichess opening row or a Wikibooks page
lists exactly its moves in that order.

| Line | Black's choice | Ends after | Note |
|---|---|---|---|
| giuoco-pianissimo (main) | 3...Bc5 4.c3 Nf6 5.d3 d6 | 9.h3 | |
| pianissimo-with-a6 | 5...a6 | 5...a6 | White's answer is not trained (no source in this order) |
| pianissimo-with-d5 | 5...d5 | 5...d5 | Same; all texts AI-written |
| classical-la-bourdonnais | 4...d6 | 6...Bb6 | |
| classical-closed-tarrasch | 4...Qe7 | 9.Re1 | |
| two-knights-modern | 3...Nf6 4.d3 Bc5 | 4...Bc5 | Transposes to the main line |
| two-knights-modern-be7 | 4...Be7 | 4...Be7 | White's answer is not trained |
| two-knights-modern-h6 | 4...h6 | 5...d6 | All texts AI-written |
| hungarian-defense | 3...Be7 | 6...Ne4 | |
| paris-defense | 3...d6 | 3...d6 | White's answer (4.d4) only in the summary |
| anti-fried-liver | 3...h6 | 3...h6 | White's answer (4.d4) only in the summary |
| rousseau-gambit | 3...f5 | 4.d3 | Listed mistake 4.exf5 (engine: loses 145 cp) |
| blackburne-shilling-gambit | 3...Nd4 | 4.Nxd4 | Listed mistake 4.Nxe5 |

Texts: 44 sourced (Wikibooks, permanent revision links), 30 AI-written. Engine check: 75 moves,
0 flagged.

## Left out for lack of a source

Replies people play often (the Lichess Opening Explorer was used only to find these; no
numbers are stored) for which neither source lists a line in this course's move order:

- After 4.c3 Nf6 5.d3: 5...O-O, 5...h6, 5...Bb6, 5...a5. The Lichess rows for these use the
  4.O-O order, which would add a second White move at move 4.
- After 4.c3: 4...Bb6, 4...Qf6, 4...Nge7.
- After 3...Nf6 4.d3: 4...d5, 4...d6.
- After 3.Bc4: 3...g6.
- Deeper Black choices inside the main line (for example 7...Bg4 instead of 7...a6) appear
  only in Wikibooks theory tables on earlier pages, not as page titles or Lichess rows.

These could be added if a Wikibooks page is written for them, or if the repertoire accepts
the 4.O-O move order.
