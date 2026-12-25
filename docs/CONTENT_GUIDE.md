# Content guide

How to add or change an opening course or a trap. Adding one means adding data files only. No
code changes are needed. Rules on sources come from `CLAUDE.md`; this guide shows how to
follow them.

## Files

```text
content/
  openings/<course-id>/
    course.yaml              the course
    lines/<line-id>.yaml     one line per file
  traps/<trap-id>.yaml       one trap per file, for the random opening player
  sources/
    sources.yaml             registry of allowed sources (the validator checks against it)
    lichess-chess-openings/  CC0 opening-name tables, stored unchanged
  reports/engine/            engine check output, committed for review
  reports/traps/             candidates found by `find-traps`, committed for review
  SOURCES.md, LICENSE.md     source licences and the content licence
```

IDs are lowercase slugs (`giuoco-pianissimo`). The folder name must equal the course `id`, and
each file name must equal the line `id`. Users' progress refers to these IDs, so **do not
rename an ID once it has been released**.

## course.yaml

```yaml
schema_version: 1
id: italian-game-white
name: "Italian Game (White)"
side: white                  # the side the user plays
eco_codes: [C50, C53, C54]
summary:
  text: "..."
  provenance: { ... }        # see Provenance
main_line_id: giuoco-pianissimo
line_order:                  # every line, main line first; also the order shown to users
  - giuoco-pianissimo
  - two-knights-modern
no_trap_reason: "..."        # only if no trap was found, see Traps
```

## Line files

```yaml
schema_version: 1
id: two-knights-modern
course_id: italian-game-white
name: "Two Knights Defence: 4.d3"
kind: side                   # main (exactly one per course) or side
parent_line_id: giuoco-pianissimo   # side lines only: the line this one branches from
moves: [e4, e5, Nf3, Nc6, Bc4, Nf6, d3, Bc5]   # standard SAN from the start position
move_sources:                # who says these moves are theory (see Move sources)
  - id: lichess-chess-openings
    locator: "C50 Italian Game: Giuoco Pianissimo, Normal"
    up_to_ply: 8
notes:                       # optional; shown when the move at `ply` is played
  - ply: 7
    text: "..."
    provenance: { ... }
mistakes:                    # optional; wrong moves by the trained side
  - ply: 7                   # the ply where the line plays its own move
    move: Nxe5
    title: "Takes the bait"
    reason: "..."
    refutation: [Qg5]        # the punishing moves that follow, starting with the opponent
    provenance: { ... }
summary:                     # shown when the line is finished
  why_good: { text: "...", provenance: { ... } }
  main_idea: { text: "...", provenance: { ... } }
  plans: { text: "...", provenance: { ... } }   # optional
quiz:                        # needed unless the line ends the game; asked in random play
  advantages:                # what the trained side has more or better of in the final position
    correct: [development]   # every clear advantage; a full answer names all of them
    arguable: [space]        # optional: open to debate, so it counts neither way
    why: { text: "...", provenance: { ... } }
  plan:
    correct: "..."           # the right plan
    wrong: ["...", "..."]    # two or three plans that are clearly wrong here
    why: { text: "...", provenance: { ... } }
```

- Ply 1 is White's first move, ply 2 Black's first move, and so on.
- Write SAN in its standard form (`Nxe5`, `O-O`, `Bxf7+`). The validator reports a
  non-standard form together with the standard one.
- The branch point of a side line is **computed** from the moves (the longest common
  start with its parent). It is never written down.
- Two lines may reach the same position by different move orders. The app joins them
  automatically, because positions are compared, not move lists.

### Quiz questions

- Advantages: `king-safety`, `pawn-structure`, `piece-activity`, `space`, `development`,
  `centre-control`, `material`, or `none` when there is no clear advantage. Many sound openings
  end level, above all for Black: say so instead of naming something doubtful. `none` is then the
  only correct answer; `arguable` may still list others.
- Compare both sides in the final position before writing the lists: count developed pieces, centre
  pawns and material. If the opponent has as much of something, it is not an advantage. If the
  difference is gone after the opponent's next move (a recapture, castling), it is `arguable`.
  So `king-safety` counts only if the opponent cannot castle at once.
- Count `material` after the captures that are forced, not in the middle of an exchange.
- Base the answers on the line's own explanations. Mark `why` as sourced only when the page
  supports all of it, otherwise `ai`.
- A wrong plan must be clearly wrong in the final position, not just less precise, and its moves
  must be possible there. Do not let
  the right plan stand out by being much longer than the others.
- The app shuffles the plans, so no text may refer to their order.

## Move sources

Every move needs a source. **AI never invents moves.** If no source covers the rest of a line,
end the line earlier.

`move_sources` is a list. Each entry covers the moves up to and including `up_to_ply`. The
`up_to_ply` values must increase, and the last one must equal the number of moves. An entry
covers only what its locator really shows:

| Source id | Locator | The validator checks |
|---|---|---|
| `lichess-chess-openings` | `"<ECO> <exact name>"` | the named row starts with exactly the covered moves |
| `wikibooks-chess-opening-theory` | page title, e.g. `Chess Opening Theory/1. e4/1...e5` | the moves in the title start with exactly the covered moves |
| `stockfish` | `"best move"` | only as the last entry, covering one move: the trained side's final move |

A row or page may go on past the covered moves, so a line can end earlier than its source
(for example on the trained side's move); it may never differ from it.

**Lines end on the trained side's move**, so the last move is one the user plays. Do not
cut the opponent's last move to get there. If no source lists the answer to it, add one final
move from the engine:

```sh
make content-tool ARGS="engine-best e4 e5 Nf3 Nc6 Bc4 d6"     # prints the best move, e.g. c3
```

```yaml
move_sources:
  - id: lichess-chess-openings
    locator: "C50 Italian Game: Paris Defense"
    up_to_ply: 6
  - id: stockfish
    locator: "best move"
    up_to_ply: 7
```

`engine-best` uses the same engine limits as the engine check, so the result repeats; the check
flags an engine move that is not the engine's best. The app tells the user that the move is
the engine's choice. Texts about that move are still sourced or marked `ai`; "the engine plays
it" is not an explanation.

Two entries can be combined: for example, a Lichess name for the first 6 moves and a Wikibooks
page for the 7th.

## Provenance

Every text shown to users has a `provenance`, and there are exactly two kinds:

```yaml
provenance:
  origin: sourced
  source_id: wikibooks-chess-opening-theory
  url: "https://en.wikibooks.org/w/index.php?title=...&oldid=4638034"   # exact revision
  retrieved_at: 2026-12-23
```

```yaml
provenance: { origin: ai }
```

- Use `sourced` only when the page supports the **whole** text. Paraphrase in your own words;
  do not copy sentences.
- If a text mixes sourced facts and your own reasoning, split it into a sourced part and an
  AI part, or mark the whole text `ai`. Never attach a source to a claim it does not make.
- Wikibooks URLs must be permanent revision links (`oldid=`), so the cited text cannot change
  later. The `wikibooks` tool command prints them.
- Never invent popularity numbers, quotes, URLs or attributions. Popularity data from the
  explorer helps choose lines but is never written into courses. Trap files are the exception:
  they store the measured numbers (see [Traps](#traps)).

### Formatting in texts

- Write moves in standard notation (`4.d3`, `4...d6`, `...Bc5`, `Nf3`). The app shows them in
  bold and, in the trainer, highlights the move on the board when it is hovered. A move
  number makes the link exact; without one the app looks the move up by name.
- `**words**` are shown in bold. Use it sparingly, for the one or two words that matter
  most. Formatting never changes what a source supports: the provenance rules above still
  apply to the whole text.

## Traps

A trap is a position after an opponent's move in which many players choose a losing reply. The
random opening player steers towards traps and uses their texts in the review.

**Every course needs at least one trap** against its side that passes through the position where
the course starts (after the moves all its lines share). Search for one with
`find-traps <course-id>`. If nothing meets the limits below, write `no_trap_reason` in
`course.yaml`: one or two sentences on what was searched and found. The validator reports an
error if both are missing, and also if a trap exists and the reason is still there.

```yaml
schema_version: 1
id: scholars-mate-queen-h5       # equals the file name
name: "Scholar's Mate threat"    # a known name, or a plain description; never an invented name
against: black                   # the side the user plays
moves: [e4, e5, Bc4, Nc6, Qh5]   # the last move sets the trap
move_sources:
  - id: lichess-opening-explorer
    locator: "e4 e5 Bc4 Nc6 Qh5" # exactly the covered moves
    up_to_ply: 5
idea: { text: "...", provenance: { ... } }      # what the trap threatens
mistakes:                        # the popular replies that lose 150 cp or more
  - move: Nf6
    title: "Overlooks the mate"
    reason: "..."
    refutation: [Qxf7#]          # starts with the move that punishes it
    share: 0.31                  # measured share of players who choose it
    provenance: { ... }
answer: { move: Qe7, text: "...", provenance: { ... } }   # a good reply
popularity:
  source_id: lichess-opening-explorer
  url: "https://lichess.org/analysis/standard/<FEN with underscores>#explorer"
  retrieved_at: 2026-12-25
  players: "rated below 1200 on Lichess"
  games: 12345                   # games that reached the position
```

(The numbers above only show the format.)

- **A trap needs:** at least 500 games, at least 25% of the players choosing replies that lose
  150 cp or more, and a trap move that costs its side at most 150 cp. Known traps have to pass
  the same limits.
- **Find candidates for a course:** `make content-tool ARGS="find-traps <course-id>"` (needs
  `LICHESS_TOKEN` in `.env`; `--requests` limits the number of explorer requests, 60 by default,
  about three minutes). It writes `reports/traps/<course-id>.md` and `.json`.
- **Find candidates in all openings:** the same command without a course. It writes
  `reports/traps/candidates.md` and `.json`. A stopped search continues from its cache.
- **Measure a trap you know:** `make content-tool ARGS="check-trap 'e4 e5 Bc4 Nc6 Qh5'"` prints
  how often each reply is played and what it loses, and whether the limits are met.
  If `find-traps <course-id>` finds nothing, measure the known traps and tempting mistakes of
  the opening this way before writing a `no_trap_reason`.
- **Copy the shares and game counts from the report**, never estimate them.
- A course move cannot be a mistake, and no two traps may end in the same position. If two
  candidates are the same idea one move apart, keep the better one.
- **Check:** `make validate-content` and `make engine-check COURSE=traps`. On a busy
  machine, searches may hit the safety time limit and be flagged as cut off; run it again (finished
  results are cached). The engine check flags a
  trap move that costs too much, a "mistake" that loses too little, and an answer or a
  refutation move that loses more than 80 cp.

## Workflow

All commands run in Docker (`make` targets, using the `tools` service).

1. **Find the moves.** Show the Lichess names along a sequence and the Wikibooks page for it:

   ```sh
   make content-tool ARGS="names e4 e5 Nf3 Nc6 Bc4 Nd4"
   make content-tool ARGS="wikibooks e4 e5 Nf3 Nc6 Bc4 Nd4"          # add --full for the whole page
   make content-tool ARGS="explorer e4 e5 Nf3 Nc6 Bc4"               # needs LICHESS_TOKEN in .env
   make content-tool ARGS="engine-best e4 e5 Nf3 Nc6 Bc4 h6"          # a line's final engine move
   ```

   The Wikibooks command prints the revision, its permanent link and the next moves that have
   their own pages. Responses are cached in `tools/content/.cache/` (not committed), and
   requests are limited to one per second.

2. **Write the files**, following the rules above: the course, its lines with a `quiz` each, and
   the course's trap.

3. **Validate:** `make validate-content`. Fix every error. Warnings point at things to review,
   for example several trained-side moves in one position.

4. **Engine check:** `make engine-check` (or `make engine-check COURSE=<id>`). Stockfish runs
   with one thread, a fixed node count and the hash cleared between positions, so the results
   repeat. It checks every trained-side move, every listed mistake and the punishing side's
   moves in each refutation. It flags:
   - a course move or refutation move that loses more than 80 cp against the engine's best;
   - a listed mistake that loses less than 80 cp;
   - a search cut off by the safety time limit (such results are never cached).

   It also checks that a move with source `stockfish` is still the engine's best move.
   It writes `content/reports/engine/<course>.md` and `.json`. Review every flag: fix or
   shorten the line, or remove the mistake. Keep a known gambit only if its text honestly
   states the risk. The engine supports tactical claims only; never call a text "verified"
   because of it.

5. **Commit** the content files and the engine report together.

## Checklist for a new course

- [ ] Folder and file names match the IDs; exactly one main line; `line_order` lists all lines.
- [ ] About 25 lines (at least 15), never padded. Report the real count.
- [ ] Every move is covered by `move_sources`.
- [ ] Every line has a `quiz` (except a line that ends the game), written from the final position.
- [ ] `find-traps <course-id>` was run, its report is committed, and the course has a trap or a
      `no_trap_reason`.
- [ ] Every text has a provenance; sourced texts use permanent revision links.
- [ ] `make validate-content` shows 0 errors.
- [ ] `make engine-check` flags are reviewed (course and `traps`) and the reports are committed.
- [ ] Any new source is added to `sources/sources.yaml`, `SOURCES.md` and, if it changes the
      licence, `LICENSE.md`.
