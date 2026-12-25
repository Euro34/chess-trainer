# Plan: more openings

Status: **both batches are written (23 courses, 377 lines).** The owner approved batch 1 on
2026-12-25. Batch 2 awaits the owner's review.

## Where the list comes from

The choice of openings was compared with the public course list on chessigma.com (28 courses,
read on 2026-12-25). Only the opening names and the side trained were used. Its lines, move
choices and texts are not copied (see `CLAUDE.md`). Every move comes from the Lichess
opening table or Wikibooks, plus at most one final Stockfish move, as in the existing courses.

Five of the 28 are already covered: Italian Game (White), London System (White), Queen's Gambit
(White), Sicilian Defence (Black) and playing against the London (Black). The other 23 are
listed here.

## Totals

| | Courses | Main lines | Side lines | Total lines |
|---|---|---|---|---|
| Batch 1, White | 6 | 6 | 120 | 126 |
| Batch 1, Black | 8 | 8 | 158 | 166 |
| Batch 2, White | 7 | 7 | 61 | 68 |
| Batch 2, Black | 2 | 2 | 15 | 17 |
| **New, all** | **23** | **23** | **354** | **377** |
| Existing, White | 4 | 4 | 77 | 81 |
| Existing, Black | 4 | 4 | 69 | 73 |
| **All courses, White** | **17** | **17** | **258** | **275** |
| **All courses, Black** | **14** | **14** | **242** | **256** |
| **All courses** | **31** | **31** | **500** | **531** |

All counts are real.

## Batch 1: courses of 15 lines or more (14 courses, 292 lines)

"Sourced pool" was the estimate of the most lines the sources allow. "Planned" and "Written"
include the one main line.

| Course id | Side | Starts with | Sourced pool | Planned | Written |
|---|---|---|---|---|---|
| `ruy-lopez-white` | White | 1.e4 e5 2.Nf3 Nc6 3.Bb5 | 90 | 25 | 25 |
| `english-opening-white` | White | 1.c4 | 61 | 25 | 25 |
| `kings-gambit-white` | White | 1.e4 e5 2.f4 | 41 | 25 | 25 |
| `kings-indian-attack-white` | White | 1.Nf3 and 2.g3 | 34 | 25 | 18 |
| `caro-kann-white` | White | 1.e4 c6 2.d4 d5 3.Nc3 | 23 | 17 | 18 |
| `bishops-opening-white` | White | 1.e4 e5 2.Bc4 | 20 | 15 | 15 |
| `open-game-black` | Black | 1.e4 e5 2.Nf3 Nc6, without 3.Bc4 | 151 | 25 | 25 |
| `kings-indian-defense-black` | Black | 1.d4 Nf6 2.c4 g6 | 73 | 25 | 25 |
| `caro-kann-black` | Black | 1.e4 c6 | 52 | 25 | 25 |
| `french-defense-black` | Black | 1.e4 e6 | 51 | 25 | 25 |
| `slav-defense-black` | Black | 1.d4 d5 2.c4 c6 | 22 | 16 | 18 |
| `petrov-defense-black` | Black | 1.e4 e5 2.Nf3 Nf6 | 21 | 16 | 17 |
| `dutch-defense-black` | Black | 1.d4 f5 | 21 | 16 | 16 |
| `pirc-defense-black` | Black | 1.e4 d6 2.d4 Nf6 | 20 | 15 | 15 |

White: 6 courses, 126 lines (132 planned). Black: 8 courses, 166 lines (163 planned). Each
course report lists its lines and what was left out. `open-game-black` leaves out 3.Bc4
because `italian-game-black` already trains it.

## Batch 2: short courses, below the 15-line minimum (9 courses, 85 lines)

The sources hold too few lines for these. The owner agreed to an exception like the one made for
the London courses. They are not padded.

| Course id | Side | Starts with | Sourced pool | Planned | Written |
|---|---|---|---|---|---|
| `fried-liver-white` | White | 1.e4 e5 2.Nf3 Nc6 3.Bc4 Nf6 4.Ng5 | 16 | 12 | 13 |
| `vienna-gambit-white` | White | 1.e4 e5 2.Nc3 and 3.f4 | 13 | 10 | 11 |
| `jobava-london-white` | White | 1.d4, 2.Nc3 and 3.Bf4 | 13 | 10 | 12 |
| `vienna-game-white` | White | 1.e4 e5 2.Nc3 and 3.Bc4 | 11 | 8 | 10 |
| `ponziani-white` | White | 1.e4 e5 2.Nf3 Nc6 3.c3 | 8 | 6 | 8 |
| `scotch-game-white` | White | 1.e4 e5 2.Nf3 Nc6 3.d4 | 7 | 5 | 7 |
| `queens-gambit-accepted-white` | White | 1.d4 d5 2.c4 dxc4 3.e4 | 7 | 5 | 7 |
| `scandinavian-defense-black` | Black | 1.e4 d5 | 11 | 8 | 9 |
| `englund-gambit-black` | Black | 1.d4 e5 | 8 | 6 | 8 |

White: 7 courses, 68 lines (56 planned). Black: 2 courses, 17 lines (14 planned). These courses use
nearly every candidate line, so they came out longer than the 75% estimate.

## How the numbers were estimated

- **Sourced pool:** the stored Lichess table and the Wikibooks page titles (listed on
  2026-12-25) were merged into one move tree. The trained side plays one move per position and
  the opponent plays every listed move. Where the plan does not fix the trained move, the one
  giving the most lines was taken, so the pool is an upper limit. Transpositions were not
  merged and no move was checked by the engine.
- **Planned:** 75% of the pool, at most 25. The three existing courses that were not trimmed to
  size kept 51 of 68 possible lines (13 of 15, 23 of 34, 15 of 19), which is 75%.

## Things to watch

- **Gambits:** only the Englund Gambit is flagged by the engine check: 1...e5 loses 104 cp. It
  stays because its text states honestly that it is unsound. The King's Gambit and the Vienna
  Gambit stay below the 80 cp limit.
- **Overlap:** `fried-liver-white` plays 4.Ng5 where `italian-game-white` plays 4.d3, and
  `queens-gambit-accepted-white` plays 3.e4 where `queens-gambit-white` plays 3.Nf3. This is
  allowed between courses, but a user training both has two moves in one position.

## Order of work

1. Done: write batch 1, following the checklist in [CONTENT_GUIDE.md](CONTENT_GUIDE.md). Each
   course got validation, an engine check, a course report and its own commit.
2. Done: the owner reviewed batch 1 and agreed to batch 2.
3. Done: write batch 2 in the same way.
4. Now: stop for the owner's review of batch 2.
