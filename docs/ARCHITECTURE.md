# Architecture

How the chess trainer is built and why. Sections marked *(planned)* describe agreed designs
that are not implemented yet; the phase that builds them is named. Where this document differs
from the original project prompt, this document wins (see [Decision log](#decision-log)).

## Phase status

| Phase | Scope | Status |
|---|---|---|
| 1 Foundation | Repository, Docker, tooling, app shell, health check | Done (merged) |
| 2 Content pipeline | Schema, validator, source import, engine check, `italian-game-white` (1 main + 4 side lines) | Done (merged) |
| 3 Trainer | Board, Learn and Practice, all judging results, end-of-line explanations | Done (merged) |
| 4 Progress | Attempts, FSRS review, dashboard, mixed practice, settings, sources page | Done (merged) |
| 5 My Games | Chess.com import, opening report with statistics, engine quality job, connection to the courses | Done (merged) |
| 6 Content | Eight courses with reports (`content/reports/courses/`): `italian-game-white` (13 lines), `italian-game-black` (23), `queens-gambit-declined-black` (15), `london-system-white` (11), `london-system-black` (7), `queens-gambit-white` (28), `sicilian-defense-black` (28) and `sicilian-defense-white` (29) | Done (merged) |
| 7 Random play | Openings page grouped by side, random opening player with surprises and end-of-game questions | Done (merged) |
| 8 Polish | Accessibility, end-to-end test, README screenshots, review against the prompt | Not started |
| 9 More openings | 23 more courses in two batches, see [OPENINGS_PLAN.md](OPENINGS_PLAN.md). Batch 1: 14 courses, 292 lines. Batch 2: 9 short courses, 85 lines | Done (merged) |
| 10 Random play redesign | Rated and Training modes, theory before the engine, a review of every move, a rating per side, blocked replies, free analysis at any step, 47 traps from beginners' games (`content/traps/`: 25 against Black, 22 against White), questions at the end of 530 of 531 lines | Built, awaiting review |

## Overview

```text
 browser ──► 127.0.0.1:8080 ──► frontend container (nginx, unprivileged)
                                  │  /          → built React app (static files)
                                  │  /api/*     → proxy
                                  ▼
                               backend container (FastAPI, uid 1000, no published port)
                                  ├── /content   read-only bind mount of ./content (course data)
                                  ├── /data      named volume chess-data (SQLite, user data only)
                                  └── Stockfish  Debian package, spoken to over UCI
```

- Only nginx publishes a port, and only on `127.0.0.1`. The backend is reachable only on the
  internal Compose network.
- Both production containers have read-only root filesystems (a tmpfs for `/tmp`), drop all
  Linux capabilities and set `no-new-privileges`.
- Nothing calls the internet at runtime. The images download dependencies at build time only.
- `docker-compose.dev.yml` overrides the stack for hot reload: Vite dev server on
  `127.0.0.1:5173` (proxying `/api` to the backend) and `uvicorn --reload`, with the source
  folders bind-mounted. Normal file watching works under Docker Desktop; polling is available
  through `VITE_USE_POLLING=true` but is off.

## Repository layout

```text
backend/            FastAPI app (Python 3.15, uv, lockfile uv.lock)
  app/
    main.py         app factory: lifespan, error handlers, routers
    runtime.py      objects built once at startup (settings, DB engine, engine info, content)
    health.py       GET /api/health
    analysis.py     POST /api/analysis/evaluate (the evaluation bar)
    export_openapi.py   prints the OpenAPI schema (used by `make gen-api`)
    core/           config, database + migrations, error format, logging, item registry
    chess_core/     chess logic shared by all training modules: positions.py, engine.py,
                    analysis.py (the shared live-judging engine), winning_chances.py
    modules/
      openings/     router.py -> service.py -> judging.py / presenters.py; schemas.py;
                    progress_items.py (describes lines for progress);
                    play_router.py -> play.py -> play_game.py (rules, theory, replaying a
                    game), play_bot.py, play_questions.py, play_review.py; blocks.py
        content/    content schema, loader, validator, position graph, catalog, stats
      progress/     attempts, FSRS review states: router -> service -> repository; models;
                    ratings.py (Elo-style ratings)
      settings/     user settings: router -> repository; models
      tactics/ puzzles/ endgames/   README placeholders
  migrations/       Alembic; run automatically at startup
  tests/
frontend/           React + TypeScript (Vite), lockfile package-lock.json
  nginx/            production server config
  openapi.json      schema exported from the backend (input to type generation)
  src/
    app/            routes, layout, providers, error and 404 pages
    features/       one folder per area: openings, review, dashboard, coming-soon, settings, sources
    shared/         api client and generated types, board (with eval bar and notation
                    highlighting), theme, UI components
content/            DATA ONLY: course and trap YAML, source data, engine reports (see CONTENT_GUIDE.md)
tools/content/      content CLI: validate, engine-check, imports, authoring lookups; tests/
docs/               ARCHITECTURE.md (this file), CONTENT_GUIDE.md
```

## Backend

### Layers and dependency direction

```text
router  ──►  service  ──►  repository  ──►  database
   │            │
   └────────────┴──►  chess_core (pure chess: positions, judging helpers, engine)
```

- Routers translate HTTP to service calls and back; services hold the rules; repositories
  hold SQL. Nothing points the other way.
- `chess_core` must not import FastAPI, SQLAlchemy, `app.core.database` or any module. This
  keeps it reusable by future tactics, puzzles and endgames modules.
- Modules (`modules/openings`, `modules/progress`, ...) never import each other's internals.
  If two modules need the same thing, it belongs in `chess_core` or `core`.
- Progress learns about content through `core/items.py`: each training module registers an
  `ItemCatalog` that describes its items (title and group), and `main.py` wires them into an
  `ItemRegistry`. Openings provides `OpeningLineItems`; progress never imports openings.
- Ratings work the same way: `core/ratings.py` defines the `RatingBook` interface, progress
  implements it, and the random opening player uses it without importing progress. Tactics can
  use it later.
- The settings module only stores data, so its router uses the repository directly.
- The app factory (`create_app`) takes `Settings`, so tests build isolated apps with temporary
  paths instead of patching globals.

### Startup (lifespan)

1. Configure logging.
2. Run Alembic migrations to `head` (programmatically, `app/core/database.py`).
3. Create the SQLAlchemy engine.
4. Probe the engine once (start Stockfish, read its UCI `id name`, quit). The result is kept in
   the runtime so health checks do not start an engine process every 15 seconds.
5. Load and validate all content (`load_catalog`). Issues are logged. Content with errors makes
   the health check report `error`, so a broken content change is visible at once.

### Configuration

Environment variables, read by `pydantic-settings` (`app/core/config.py`):

| Variable | Default (in the image) | Meaning |
|---|---|---|
| `CONTENT_DIR` | `/content` | Read-only content root |
| `DATABASE_URL` | `sqlite:////data/chess-trainer.db` | User data database |
| `ENGINE_PATH` | `/usr/games/stockfish` | UCI engine binary |
| `ENGINE_PROBE_TIMEOUT_SECONDS` | `10` | Startup probe limit |
| `LOG_LEVEL` | `INFO` | Log level |
| `ENGINE_NODES` | `2000000` | Nodes per engine search |
| `ENGINE_TIME_LIMIT_SECONDS` | `15` | Safety stop per search; a cut-off result is not trusted |
| `ENGINE_THREADS` | `1` | Engine threads (1 keeps results repeatable) |
| `ENGINE_HASH_MB` | `16` | Engine hash size |
| `JUDGE_ENGINE_NODES` | `300000` | Nodes per search when judging a move live (two searches per move, about 1 s each) |
| `JUDGE_ENGINE_TIME_LIMIT_SECONDS` | `4` | Safety stop per live search; a cut-off search counts as no engine result |
| `JUDGE_ENGINE_CACHE_SIZE` | `4096` | Live results kept in memory |
| `JUDGE_PLAYABLE_LOSS_CP` | `50` | Largest loss for `playable`; more is `engine_mistake` |
| `PLAY_INACCURACY_LOSS_CP` | `25` | Largest loss the review calls good; more is an inaccuracy, and above `JUDGE_PLAYABLE_LOSS_CP` a mistake |
| `PLAY_TRAP_SHARE` | `0.75` | Share of the surprises that are traps; the others are blunders |
| `PLAY_SURPRISE_LATEST_TURN` | `5` | A blunder is planned for the bot's turn 2 to this one |
| `PLAY_BLUNDER_MIN_LOSS_CP` / `PLAY_BLUNDER_MAX_LOSS_CP` | `100` / `300` | What a blunder of the bot may cost it |
| `PLAY_ENGINE_CANDIDATES` | `12` | Engine moves (MultiPV) used to check table moves and to avoid blocked ones |
| `PLAY_FOLLOWUP_MOVES` | `3` | Moves the user plays after theory ends or after a surprise |
| `PLAY_EQUAL_CP` / `PLAY_CLEAR_CP` | `30` / `100` | Limits of "about equal" and "clearly better or worse" |
| `PLAY_BAND_TOLERANCE_CP` | `15` | The neighbouring answer also counts this close to a limit |
| `PLAY_ZERO_SCORE_LOSS` | `0.30` | Winning chances lost in one game that make its score 0 |
| `RATING_PAR` | `1000` | The rating at which half of the points are expected |
| `RATING_K_NEW` / `RATING_K` | `64` / `32` | How far one game moves the rating: first games / later |
| `RATING_NEW_GAMES` | `20` | Number of games that count as the first ones |
| `REVIEW_DESIRED_RETENTION` | `0.9` | FSRS target probability of remembering a line when it is due |
| `CHESSCOM_CONTACT` | empty | Optional contact added to the User-Agent sent to Chess.com; never logged or stored |
| `MY_GAMES_REQUEST_TIMEOUT_SECONDS` | `20` | Timeout per Chess.com request |
| `MY_GAMES_RATE_LIMIT_RETRIES` | `3` | Retries after HTTP 429 |
| `MY_GAMES_RATE_LIMIT_BACKOFF_SECONDS` | `5` | First wait after 429; doubles each retry (Retry-After wins if longer) |
| `MY_GAMES_MIN_GAMES_FOR_LABEL` | `10` | Fewest games for "Strong" / "Needs work" |
| `MY_GAMES_ENGINE_NODES` | `150000` | Nodes per position in the My Games engine check |
| `MY_GAMES_ENGINE_TIME_LIMIT_SECONDS` | `5` | Safety stop per position |
| `MY_GAMES_EVAL_PLY` | `20` | Evaluate my position after this ply (20 = after move 10) |
| `MY_GAMES_MISTAKE_WINDOW_PLIES` | `20` | Look for my mistakes within these first plies |
| `MY_GAMES_MISTAKE_LOSS_CP` | `100` | A move losing more than this is a mistake |

The `ENGINE_*` limits are for the content engine check; live judging uses the lighter
`JUDGE_ENGINE_*` limits so answers come quickly.

### Error format

Every error response, expected or not, has this shape (`app/core/errors.py`):

```json
{ "error": { "code": "not_found", "message": "Not Found", "details": null } }
```

- `AppError(status, code, message, details)` is raised for expected failures.
- HTTP errors (404, 405, ...) get a code derived from the status phrase.
- Validation errors return `422` with `code: "validation_error"` and a list of
  `{loc, msg}`. Raw input is not echoed back.
- Unexpected exceptions are logged and return `500` with `code: "internal_error"` and no
  internal detail.
- The format is declared as the shared 422/500 response in the OpenAPI schema, so the
  frontend gets a generated `ErrorResponse` type.

### Health check

`GET /api/health` returns `status` (`ok`, `degraded` or `error`), the app version, and the
state of the database, the content directory and the engine.

- `degraded` (HTTP 200): the engine is missing. The app still works; judging falls back to
  `unknown` where it would have needed the engine.
- `error` (HTTP 503): the database is unusable, or the content directory is missing or has
  validation errors (the detail says how many and to run `make validate-content`).
- When content is valid, its detail counts courses and lines, e.g. `1 course, 13 lines`.

Docker health checks: the backend checks `/api/health`; nginx checks its own `/healthz`, and
Compose starts nginx only after the backend is healthy.

### Database

- SQLite on the named volume `chess-data` at `/data`. The image creates `/data` owned by the
  non-root user, so a new volume gets the right owner.
- Alembic migrations with `render_as_batch=True`, because SQLite cannot alter most columns in
  place.
- The database stores user data only and refers to content by string IDs. Revisions:
  `0001_baseline` (empty), `0002_progress`, `0003_my_games`, `0004_random_play`:
  - `attempts`: one row per finished attempt (`item_type`, `item_id`, mode, mistakes, hints,
    failed, FSRS rating or null for Learn, `completed_at`).
  - `review_states`: one FSRS card per item (`item_type` + `item_id` as the key), stored as
    the card's JSON, with `state` and `due` repeated as columns for queries.
  - `user_settings`: one row (board theme, sound, animation speed).
  - `game_players`, `imported_games`, `game_mistakes`, `position_evals`, `http_cache`: see
    [My Games](#my-games). Imported games are user data; opening names and course traces
    are content and are worked out again from the content, never stored.
  - `rating_events`: one row per rated game (`item_type` `random_opening`, `item_id` `white` or
    `black`, score, rating before and after). `game_key` holds the seed and is unique per item,
    so a repeated request cannot count twice.
  - `blocked_replies`: what the bot must not play: a side with a position and move, or with an
    opening name.
- Item ids: `opening_line` + `<course_id>/<line_id>`, e.g.
  `italian-game-white/giuoco-pianissimo`. Other training types add their own `item_type`.
- Timestamps are stored as UTC (`UtcDateTime`, because SQLite keeps no time zone).
- A test compares the models with the migrated schema, so a model change without a migration
  fails CI.
- Progress for content that was later removed stays stored but is not shown.

## Content

The data format and the authoring workflow are described in
[CONTENT_GUIDE.md](CONTENT_GUIDE.md); this section covers how the code handles it.

- `content/openings/<course-id>/course.yaml` and `lines/<line-id>.yaml`, YAML with a
  `schema_version`. Pydantic models in `modules/openings/content/schema.py` define the shape;
  unknown keys are errors, so typos never pass silently.
- **`move_sources` is a list** of `{id, locator, up_to_ply}` with strictly increasing
  `up_to_ply`, the last one covering the final move. Locators are checked against the source:
  a Lichess locator `"<ECO> <name>"` must name a row whose moves start with exactly the
  covered moves; a Wikibooks locator is a page title whose moves start with them. A source
  may go on further, so a line can end earlier than its source, but never differ from it.
  A source with `locator_format: engine-best-move` (`stockfish`, locator `"best move"`) may
  only add the trained side's final move after a sourced part; the API marks it with
  `engine_choice: true` and the content engine check confirms it is the engine's best move.
- **`parent_line_id`** means "the line this one branches from". The branch point is computed
  from the moves (the longest shared start), never stored.
- **Provenance** is a tagged union: `{origin: ai}` or `{origin: sourced, source_id, url,
  retrieved_at}`. A sourced text's source must be in `content/sources/sources.yaml`, be
  registered for explanations, and its URL must start with one of the source's URL prefixes.
- `content/sources/lichess-chess-openings/`: the CC0 TSV files, unchanged, with the upstream
  commit in `SOURCE.yaml`, so positions can be named offline.
- `content/SOURCES.md` and `content/LICENSE.md`: licences as checked, and the content
  licence (**CC BY-SA 4.0** for courses because of adapted Wikibooks text; the TSV data stays
  CC0). Code stays GPL-3.0-or-later.

### Loading (`modules/openings/content/`)

| File | Role |
|---|---|
| `schema.py` | File shapes (Pydantic) |
| `loader.py` | Reads YAML into models; parse errors become issues with the file path |
| `opening_names.py` | Lichess TSV rows, indexed by position and by label |
| `graph.py` | Merges a course's lines into a graph keyed by position |
| `validator.py` | Chess and cross-file rules; builds the replayed lines and the graph |
| `source_checks.py` | Checks of move sources and provenance, shared by lines and traps |
| `traps.py` | Trap rules; the traps indexed by position, so the bot can steer into one |
| `catalog.py` | `load_catalog(dir)` returns the valid courses plus every issue found |
| `issues.py` | `ContentIssue(severity, location, message)` |

The graph keys positions by the first four FEN fields, with the en passant square only when an
en passant capture is legal (`chess_core.positions.position_key`). Transpositions therefore
meet at the same node.

The validator reports **errors** for: illegal or non-standard SAN (also inside refutations),
IDs that do not match folder or file names, duplicate or unknown IDs, a missing or extra main
line, a `line_order` that does not list every line exactly once, an invalid or cyclic
`parent_line_id` or a side line that does not diverge from its parent, `move_sources` that
do not cover the line or whose locator does not match, provenance problems, notes or mistakes
on an impossible ply, a mistake that is the line's own move or any course move in that
position. It reports a **warning** when the trained side has more than one course move in the
same position.

A line that does not end the game needs a `quiz`, whose answer `none` ("no clear advantage") must
stand alone, and a course needs a trap that passes through its starting position or a
`no_trap_reason`: both are errors, so an opening cannot be added without them.

For traps it also reports an error when a trap repeats another one's final position, when a
"mistake" is a course move, or when the answer is one of the mistakes.

A course or trap with errors is left out of the catalog. The app still starts, and the health check
reports the error count.

## Engine use

- Debian trixie's `stockfish` package (reports **Stockfish 17.1**) runs natively on arm64, so
  it is not built from source.
- `chess_core.engine.EngineSession.assess_move(board, move)` runs two searches: one for the
  best move and one restricted to the given move (`root_moves`). It returns both scores from
  the mover's point of view, the depth, and `complete`.
- For repeatable results: **one thread, a fixed node count per search, and the hash cleared
  (`ucinewgame`) between searches**. A time limit is kept only as a safety stop; a search
  that ends before reaching its node count is marked `complete: false`, **never cached**, and
  flagged. Exception: Stockfish stops early once it has proved a mate, so a mate score with
  fewer nodes counts as complete (before Phase 5 such results were wrongly discarded).
- Mate scores are converted with a fixed `MATE_SCORE_CP` so losses can be compared.
- **Content engine check** (`tools/content/engine_check.py`): evaluates every trained-side
  move, every listed mistake and every punishing-side move in a refutation. It flags line and
  refutation moves losing more than 80 cp and mistakes losing less than 80 cp. Results are
  cached in `tools/content/.cache/engine/`, keyed by engine name, nodes, threads, hash,
  position and move. Reports go to `content/reports/engine/<course>.{md,json}` and record
  the engine version, node count, depth and scores.
- **Live judging** (`chess_core/analysis.py`, `EngineAnalyzer`): one engine process for the
  whole app, started on the first request that needs it and restarted after a crash. A lock
  allows one search at a time. Complete results are cached in memory by position and move.
  A search cut off by the time limit is neither cached nor shown, so the judge answers
  `unknown` instead of presenting it.
- Stockfish sometimes stops on the node limit with a principal variation that holds only the
  move itself. The opponent's best reply is then found by one extra search of the position
  after the move.

## Content tools (`tools/content/`)

A command-line tool run in the `tools` Compose service (profile `tools`). The service uses
the backend dev image with `/repo` mounted, so the tool reuses the backend's schema,
validator and engine code without copying them.

| Command | Make target |
|---|---|
| `validate` | `make validate-content` |
| `engine-check [COURSE]` (`traps` for the traps only) | `make engine-check COURSE=...` |
| `find-traps [COURSE]... [--requests N] [--engines N]` | `make content-tool ARGS="find-traps <course>"` |
| `check-trap "MOVES"...` | `make content-tool ARGS="check-trap 'e4 e5 Qh5'"` |
| `import-lichess-openings --commit SHA` | `make content-tool ARGS="..."` |
| `names`, `wikibooks`, `explorer`, `engine-best` MOVES | `make content-tool ARGS="..."` (authoring lookups) |

- HTTP requests use a generic User-Agent with no personal details, at most one request per
  second. They wait and retry on 429/503 (honouring `Retry-After`) and on connection errors.
  Responses are cached on disk. Error messages never include request headers.
- `LICHESS_TOKEN` is passed only to the `tools` service and only from `.env`. It is sent in a
  header, never in a URL, and is never printed, logged or cached. Without it the explorer
  command explains what to do and the other commands work normally.

**Trap search** (`trap_finder.py`): walks the Lichess Opening Explorer from the first move in
games of players rated below 1200 (bands 0 and 1000; blitz, rapid and classical).

1. It first follows the sharp named lines of the opening table (gambits, traps, known attacks),
   the most played positions first, and then explores the replies players at that level really
   choose and the moves of the courses. Positions with fewer than 500 games are skipped.
2. A position is worth an engine check if the side that set the trap scores clearly better there
   (4 points in 100) than its colour does on average, or 10 points better after one popular
   reply.
3. Stockfish decides: at least 25% of the players choose moves losing 150 cp or more, and the
   trap move itself costs at most 150 cp.
4. Candidates are ranked by share × cost and written to `content/reports/traps/`. An author
   picks from this list; nothing becomes content by itself.

With course IDs, the search starts after the moves all lines of the course share, looks up to
eight plies further, only for traps set by the course's opponent, and writes one report per
course. This is how a new course gets its trap.

Well-known traps are measured one by one with `check-trap` against the same limits, because in a
sound opening the results of a trap are not always uneven.

Answers are cached, so a stopped search continues where it was. All limits are constants at the
top of the file.

## Openings API

| Route | Returns |
|---|---|
| `GET /api/openings/courses` | Course list |
| `GET /api/openings/courses/{course_id}` | A course with its summary, `start_fen` (after the moves all its lines share; shown on a board on the course page) and lines in `line_order` |
| `GET /api/openings/courses/{course_id}/lines/{line_id}` | Moves (UCI and SAN), notes, summary and move sources. Listed mistakes stay on the server |
| `POST /api/openings/judge-move` | The verdict on the trained side's move |
| `POST /api/openings/opponent-move` | The opponent's next move, e.g. White's first move when the user plays Black |

Every explanation carries its provenance: `{origin: "ai"}`, or `{origin: "sourced",
source_id, source_name, url, retrieved_at}`. The frontend shows it as a badge: "AI-written"
(with a tooltip and screen-reader text saying it is not from a source), or "Source: <name>",
which links to the exact revision.

`LineListItem.branch_move` is the move at `branch_ply`, so the course page can say "Branches
at Black's move 4: d6" in words.

## Analysis API

`POST /api/analysis/evaluate` with `{fen}` returns the engine's view of any position for the
evaluation bar: `available`, `engine_name`, `depth`, `score_cp` or `mate` **from White's point
of view**, `best_move` and, for a finished game, `outcome` (`checkmate`, `stalemate`, `draw`;
answered without the engine). It uses the same shared analyzer and `JUDGE_ENGINE_*` limits as
live judging, with its own cache keyed by position.

`POST /api/analysis/top-lines` with `{fen}` returns the engine's three best continuations
(MultiPV 3, the same limits), each with a score from White's point of view and at most 10
half-moves in UCI and SAN. The trainer shows them when a line is finished, labelled as
engine analysis rather than theory. Same `available`, `outcome` and `422 invalid_fen` rules as
`evaluate`; results are cached by position. Without an engine it answers
`available: false`; an invalid FEN is `422 invalid_fen`.

## Move judging

Both training endpoints are **stateless**. A request carries the course, line, mode and every
move played from the start (UCI, both sides). The backend replays the moves and finds the
position in the line **by position key**, so a different move order that reaches the same
position is accepted. Errors: `404 course_not_found` / `line_not_found`, `422 illegal_move`
(with the ply), and `409 position_not_in_line` / `wrong_turn` / `line_finished`.

The backend checks, in this order (`modules/openings/judging.py`):

| # | Result | Condition | Counts as mistake |
|---|---|---|---|
| 1 | `expected` | The next move of the current line, **or** a move that reaches a later position of the same line (re-sync to that point) | No |
| 2 | `side_line` | Reaches a position in another line of this course | No |
| 3 | `known_mistake` | Listed in the content for this position (in any line of the course) | Yes |
| 4 | `other_opening` | Reaches a position in another course, and engine loss ≤ 50 cp (or unknown) | No |
| 5 | `move_order` | One of the trained side's later moves in this line, and engine loss ≤ 50 cp. Message: "Right idea, but this line plays X first", then Take back | No |
| 6 | `other_opening` | Reaches a named position in the Lichess opening-name table, and engine loss ≤ 50 cp (or unknown) | No |
| 7 | `playable` | Engine loss ≤ 50 cp | No |
| 8 | `engine_mistake` | Engine loss > 50 cp, also when the position has a name (checks 4 and 6) | Yes |
| 9 | `unknown` | The engine is unavailable or its search was cut off | No |

The rule behind the order: **what this course's content says comes before the general name
table** (decisions 16 and 17). The table names thousands of positions. Checked earlier, it
called the course's own listed mistake 4.Bxf7+ "Italian Game: Jerome Gambit", and an early
4.d3 "Giuoco Pianissimo", hiding the course's explanation and the `move_order` hint.

- `move_order` without the engine, or with a loss above 50 cp, falls through to the later
  checks, so it can still end as a named opening, `engine_mistake` or `unknown`.
- Where several lines match, prefer the main line, then `line_order`.
- **A name does not make a move good.** A move into another opening that loses more than 50 cp
  is an `engine_mistake` and counts as one; `other_opening` still names the opening. The engine
  result is always returned when an engine is available.
- Engine results state only what the engine shows: the evaluation change, a forced mate and
  the engine's best reply. The engine is asked at most once per request, and never for a move
  the content already covers.
- **The response** has `result`, `counts_as_mistake`, the line's own move here
  (`expected_move`), and per result: `note`, `side_line`, `other_opening`, `mistake` (reason
  and refutation), `engine`. `progress` says how training continues: `line_id`, `line_ply`
  (moves of the line played; after a transposition this differs from the number of moves on
  the board), `line_complete`, `opponent_reply` with its note, and `candidate_line_ids`.
- **Continue there:** for `side_line`, `progress` already describes the side line, including
  the opponent's next move there. The client applies it without another request, so no
  second judging round is needed and transpositions into the side line work.
- **Review mode:** `side_line` has `continue_allowed: false` and no `progress`, so a due
  line cannot be dodged. It does not count as a mistake.

## Random opening player

`/openings/play` (`features/openings/play/`, backend `modules/openings/play*.py`): the user plays
White or Black against a bot that knows every course for that side, always from the first move.
The start box on the Openings page (`play/PlayStart.tsx`) sets the mode, the side, how often
traps and blunders come, and what the bot must not play. The choice travels in the URL
(`?side=white&mode=rated&surprise=sometimes`), so a reload keeps it.

| | Rated | Training |
|---|---|---|
| A costly move or listed mistake | Accepted without a word | Stops the game: take back, show the right move, or play it anyway |
| Hints | None | From the courses or the engine |
| At the end | Questions, rating change, review | Questions, review |
| Rating | Changes | Does not change |

| Route (under `/api/openings/play`) | Does |
|---|---|
| `POST /opponent-move` | The bot's move, e.g. White's first move when the user plays Black |
| `POST /judge-move` | The verdict and, if the game goes on, the bot's reply or the end of the game. In a rated game the verdict is only `accepted` |
| `POST /hint` | Moves from the courses (`source: course`) or the engine's three best moves (`source: engine`). Refused in rated games |
| `POST /grade` | Grades the answers about the final position; the right answers are sent only here |
| `POST /review` | Every move of a finished game against theory and the engine, the surprise and the score |
| `POST /rated-games` | Scores a finished rated game and changes the rating |
| `GET` / `POST /blocks`, `DELETE /blocks/{id}` | What the bot must not play |
| `GET /opening-names?q=` | Finds an opening to block |

- **Stateless with a seed.** The client picks a `seed` per game and sends `{side, mode, seed,
  surprise, blocked, moves}` every time. Each random choice is derived from the seed and the ply,
  so a repeated request gets the same answer. Everything else (who left the courses, which trap
  was set) is found by replaying the moves.
- **Theory first.** A move is judged in this order, and the engine is asked only at the end:
  1. a listed mistake of a course, or a move that falls into a trap;
  2. a move that reaches a position of any course for the side (`book`);
  3. a move that reaches a named position of the opening table (`other_opening`);
  4. the engine: up to `JUDGE_PLAYABLE_LOSS_CP` is `playable`, more is `engine_mistake`.

  The table names bad openings too (1.f3 e5 2.g4 is in it), so "theory" there means "known", not
  "good". The review shows what a theory move costs, and which openings it belongs to.
- **The bot's reply** is chosen in this order: the next move towards a trap or a planned blunder;
  a random course for the side and then one of its lines (so large courses do not dominate); a
  table move the engine finds sound; the engine's best move, for at most `PLAY_FOLLOWUP_MOVES`
  more moves. A move that transposes into a course continues there.
- **Surprises:** the user chooses never, sometimes (1 game in 4), often (1 in 2) or always. At
  most one per game.
  - About three in four are **traps** (`content/traps/`). While the game can still reach a trap,
    the bot plays towards it; traps that more people fall for come up more often. After it the
    bot answers with the engine's best moves, so falling for it is punished. Whether a trap can
    come up depends on the user's moves; if none does, the bot blunders instead.
  - The others are **blunders** that cost the bot 100 to 300 cp. All legal moves are searched at
    once and the choice is then confirmed by a full search of that move alone. Without the
    engine there are none.
  - The page tells both only in the review: the trap with its idea, the best answer and the
    measured share of players who fall for it; the blunder as the engine's judgement.
- **Blocked replies** can be added and removed at any point, in both modes: "Don't play … again"
  stands beside the bot's last move and beside its moves in the review and the analysis, and the
  "Blocked replies" list in the panel has every reply of the running game, everything blocked so
  far and a search by opening name. A block is either one reply in a position (transpositions
  included) or a whole opening by name with its variations. The client sends the current list
  with every request, so a change counts from the bot's next move on. A finished game is sent
  with the list of the bot's last decision (`state.blocked`), because that list explains why the
  game ended there; otherwise a later change could make the server reject the finished game. If
  every course reply is blocked
  the bot takes the table, then the engine. If the user steers into a blocked opening, the bot
  plays on.
- **Review** (`play_review.py`, `play/MoveReview.tsx`): each move of the user is Theory, Good
  (up to 25 cp), Inaccuracy (up to 50 cp) or Mistake, with a symbol and a word, the evaluation,
  the cost, the engine's best move and what theory plays there. Clicking a move or using the
  arrow keys shows it on the board with the evaluation bar and the engine's lines. It needs
  about one engine check per move (some seconds in total), so it loads during the questions.
- **Score and rating:** the score is 1 minus the winning chances lost by moves that are not
  theory, divided by `PLAY_ZERO_SCORE_LOSS` and never below 0
  (`chess_core/winning_chances.py` turns centipawns into winning chances). The rating is an Elo
  rating against a fixed opponent: `new = old + K × (score − expected)` with
  `expected = 1 / (1 + 10^((RATING_PAR − rating) / 400))`. There is one rating per side with its
  own start rating (800, 1200, 1600 or 2000). The backend replays and scores the game itself. If
  the engine cannot judge a move the score needs, the game is not rated and the page says so. A
  game that is left early does not count. The number is not comparable with any chess site.
- **Questions:** the evaluation (five answers, graded by the engine from the user's side) is
  always asked. A finished course line also asks for the user's advantages (several can be
  chosen, or "No clear advantage" alone) and how to play on. Each advantage comes back as found, missed, debatable or
  wrong; the question counts as right when nothing is missed and nothing wrong. The answers do
  not change the rating. A line that ends in mate and a game that left the courses only ask for
  the evaluation, where there is one.
- **The opening's name** is always visible: `progress.opening` is the last named position of the
  game so far, so it says nothing about the moves to come.
- **Progress:** a finished course line is stored as an attempt with mode `play` and rated for
  the reviews like mixed practice. Question answers are never stored.

## Free analysis

`features/openings/analysis/`, backend `modules/openings/position_analysis.py`. An "Analyse" button
stands under the board of random play (in every state), the line trainer, mixed practice, reviews
and the line viewer; `/openings/analysis` starts from an empty game. It opens the position on the
board, with a move that is still being judged, and "Back to the game" returns to exactly where the
user was, because the page stays mounted and only shows another board.

| Route (under `/api/openings/analysis`) | Does |
|---|---|
| `POST /theory` | The opening's name, what courses say about the last move, a trap it sets, and theory's next moves. No engine, so it answers at once |
| `POST /move` | The last move, whoever played it, checked like in the review: listed mistake, theory, then the engine |

- **Both sides:** unlike a game, it looks into the courses for White and for Black, and judges the
  moves of both. A listed mistake is never offered as theory.
- **Variations:** `moveTree.ts` is a pure tree (first child = main line, the others = variations).
  Playing another move starts a variation; it can be removed again. Nothing is stored.
- **Engine:** the bar, the arrow and the three lines come from one search (`/analysis/top-lines`),
  so they agree with each other. The engine is asked only when a position has stayed on the board
  for a quarter of a second, because it searches one position at a time. Moves of the lines and of
  theory can be clicked to play them.
- **What it costs:** the analysis shows what to play. Before a game is over the button says so and
  asks once: a rated game goes on as training and is not rated, and a course line finished in the
  game counts as not yet learned. Practice, mixed practice and reviews count the attempt as not yet
  learned too. In Learn, in the viewer and after the end it costs nothing.

## Trainer (frontend)

- `features/openings/trainer/trainerState.ts` is a pure reducer: `starting -> opponent ->
  your-turn -> judging -> feedback / complete`. `useTrainer.ts` performs the API calls and
  the opponent's delay (450 ms) and ignores answers that belong to an earlier attempt.
- **Learn:** the expected move is drawn as an arrow and named in the panel; notes appear as
  moves are played. **Practice this line:** no arrow. "Hint" marks the piece to move (counted
  as a hint); "Show the move" draws the arrow and marks the attempt as failed (decision 4).
  The line name is always visible.
- **View** (`?mode=view`, also a "View" button per line on the course page): look through a
  line without playing it (`trainer/LineViewer.tsx`). It opens at the end of the line with
  the explanation and the engine's continuations; ⏮ ◀ ▶ ⏭, the arrow keys, Home/End or a
  click on a move step through it, showing each move's note. It sends no judging request and
  records no attempt, so reviews are not affected. The board comes from the line's moves
  (chess.js, display only).
- After a non-`expected` result the move stays on the board, marked "(?)" in the move list,
  until the user takes it back. The feedback card has a header with an icon and a label
  (Mistake, Another opening, Side line, Move order, Playable, Not covered), a bold title, the
  explanation, the engine's numbers (your move and the best move, or for another opening the
  evaluation at the end of it, with the loss as a chip), the refutation or engine reply as
  move chips with "Play it on the board", a "Counts as a mistake" badge and the source badge.
- On wide screens the board column (eval bar, board, move input) is sticky, so it stays in
  view while the panel on the right scrolls; the board is capped to the viewport height.
- **Evaluation bar:** always beside the board, for whatever position the board shows (see
  Analysis API). White's share uses a logistic curve of the centipawn score, so +1 looks
  clearly better while +8 and +12 look alike. The value is written on the bar and the bar has
  a text label for screen readers. Results are cached per position for the session; the old
  value stays while the next position is analysed.
- **Notation in text** (`shared/board/notation.ts`, `RichText.tsx`): moves such as `4.d3`,
  `5...d6`, `...Bc5`, `Nf3`, `O-O` and "the e5-pawn" are found with a regular expression
  and shown in bold. `**words**` in content are bold too. In the trainer, hovering or
  focusing a move shows it on the board (blue arrow and squares, and in the board's label).
  The move is found in this order: the move being judged and the line's move at that point,
  the engine's best move, the refutation or reply, the game so far, the line, a legal move in
  the current position, and finally only the target square. On pages without a board the
  notation is only bold. This is a heuristic: prose such as "a4" in "adds a4 or b4" is
  treated as a move or square, which is usually what the text means.
- The end of a line shows a summary card (line name, "Perfect run" when there were no
  mistakes or hints in practice), result tiles (mistakes, hints, learned / seen / not yet),
  Replay and "Next: <line> →", then cards for "Why this is good", "Main idea from here" and
  "Plans for both sides" (when present) with provenance badges, and related lines as pills.
- The reducer tracks mistakes, hints and whether the move was shown; finished attempts are
  stored (see "Progress and review").

## Progress and review

Each line is one FSRS review item (PyPI `fsrs` 6.3.4, MIT licence, default parameters and
learning steps of 1 and 10 minutes; fuzzing on, so due dates spread a little). The backend
computes the rating from the reported outcome (`modules/progress/scheduling.py`):

| Outcome | Rating |
|---|---|
| Failed (gave up, or used "show move"), or more than two mistakes | Again |
| One or two mistakes | Hard |
| No mistakes, but a hint was used | Hard |
| Clean | Good |

Learn mode is recorded (it shows in recent results) but does not affect scheduling. Easy is
never given. After "Continue there" or in mixed practice, the line actually finished is the
one credited.

| Route | Does |
|---|---|
| `POST /api/progress/attempts` | Store an attempt; unless Learn, review the item's FSRS card. Returns the attempt and the item's new standing. `404 item_not_found` for an item the content does not have |
| `GET /api/progress/summary` | Every item with progress (status, `learned`, due date, attempts, last rating), `due_count`, `learned_count`, the last 10 attempts |
| `GET /api/progress/review-queue` | Items due now, earliest first, and `next_due_at` |
| `GET /api/progress/ratings` | Every rating with its number of games and the latest 50 games |
| `DELETE /api/progress` | Delete all attempts, cards and ratings (settings and blocked replies stay). The app asks for confirmation first |
| `GET` / `PUT /api/settings` | Board theme (green, brown, blue, grey), sound, animation speed (off, fast, normal, slow) |
| `GET /api/sources` | The source registry with licences and citation counts, and sourced / AI-written counts per course |

**Status of an item:** `new` (no card yet), `learning` (in FSRS's short learning steps),
`due` (a review is due now), `learned` (in long-term review, not due). `learned: true` means
FSRS has moved the card to long-term review; it stays true while a review is due. "Lines
learned" counts these.

**Trust:** the trainer reports the mistakes and hints of an attempt; the backend cannot
re-check them, because judging is stateless. For one local user this is acceptable; the
backend still decides the rating.

**Mixed practice** (`mode: "mixed"`, page `/openings/:courseId/mixed`): any course move is
accepted. A move into another line of the course answers `expected` (not `side_line`) and
training follows that line. When the opponent is to move, the backend picks one line at
random among all lines through the position, including lines that end there, so every line
can be completed; `candidate_line_ids` lists the lines still possible and the page shows
them. Known mistakes and the other checks work as in practice. The attempt is credited to
the line that was finished.

**Frontend:**
- The trainer records each finished attempt once (`useAttemptRecording`) and shows "Saved.
  Next review in …", or a retry button if saving failed.
- Review mode (`?mode=review`, from the review page) has no arrows and no mode switch, and
  offers the next due line at the end.
- Dashboard: due now (and later today, in local time), continue with the last course, lines
  learned, both random-play ratings with a small history line, recent results with their
  rating. Review page: due lines and a Start button.
- Course list and course page show lines learned and each line's status (symbol and word).
- Settings: board colours (applied through `data-board-theme` on `<html>`), sound (made
  with the Web Audio API, no audio files: a wooden knock for a move, and variants for captures,
  castling, checks, promotions, premoves, mistakes and finished lines; also switched beside the
  board), piece animation speed (always off when
  the OS asks for reduced motion), and reset progress with an inline confirmation step.
- Summaries and the review queue refresh every minute, since reviews come due over time.

## My Games

An opening report from the owner's own Chess.com games, at `/my-games`. Backend module
`modules/game_analysis`; it uses `chess_core` and reaches the openings module only through
`OpeningsService.describe_game` (implemented in `modules/openings/game_lookup.py`).

```
router -> MyGamesService -> GameRepository (SQLite)
                         -> JobManager (one background thread, one job at a time)
                              import: ChessComClient (GameSource) -> run_import
                              engine check: its own Stockfish process -> run_engine_check
                         -> OpeningsService.describe_game (names, course traces)
                         -> report.py + stats.py (pure functions)
```

### Import

- The only network access of the running app, and only when Import is pressed. `GameSource`
  is a small interface (archive ids newest first, then one archive); `ChessComClient` is the
  only implementation. A Lichess importer would be a second one (not built).
- URLs: `https://api.chess.com/pub/player/{username}/games/archives`, then
  `.../games/YYYY/MM`. The username must match `^[A-Za-z0-9_-]{1,50}$` (Chess.com does not
  publish its rules; this keeps anything that could change the URL out) and is lower-cased.
  Archive URLs from the response are accepted only for this player on this host. Redirects
  are never followed.
- One request at a time (one job at a time). Each response is stored with its ETag and
  Last-Modified (`http_cache`, body zlib-compressed); the next request sends If-None-Match
  (or If-Modified-Since) and a 304 reuses the stored body. 404 for the player = "no such
  player"; 404 for a month = empty month; 410 = stop, never retried; 429 = wait
  `backoff * 2^attempt` seconds (or Retry-After if longer), then give up after the retries.
- User-Agent: `chess-trainer/0.1 (personal local app)`, or `chess-trainer/0.1 (+contact)` if
  `CHESSCOM_CONTACT` is set. Chess.com recommends a contact but does not require one.
- Months are read newest first; within a month games are sorted by end time (newest first),
  filtered, and collected until N match. If fewer exist, the result says how many.
- **Missing fields** (Chess.com documents `time_class`, `rated` and `initial_setup` for the
  live format, not for monthly archives; no live response has been checked yet):
  - no `time_class`: derived from `time_control`: `a/b` is daily; otherwise base + 40 ×
    increment seconds: under 180 bullet, under 600 blitz, else rapid (our reading of
    Chess.com's split);
  - no `rated`: unknown; such games are kept even with "rated only" and counted;
  - no `rules`: standard chess, but the PGN must still start from the normal position.
- **Skipped** (counted by reason): variants, custom start positions, no moves, unreadable
  PGN, games of other players, conflicting results, missing required fields.
- **Result:** the side whose result code is `win` won; when neither side has `win` the game
  was drawn (Chess.com's draw codes include `agreed`, `repetition`, `stalemate`,
  `insufficient`, `50move`, `timevsinsufficient`). The PGN `Result` tag must agree.
- Stored per username, de-duplicated by `(username, url)`, with moves as UCI. Deleting a
  username removes its games, engine results, import record and cached responses.
- Data freshness: Chess.com refreshes archives with a delay; the page shows when the import
  ran, the newest month's Last-Modified, and says recent games may be missing.

### Report

- The report covers the latest import's selection: its N, time class and rated filter. A
  time-class filter narrows it further, and the page warns when time classes are mixed.
- **Naming:** each game is replayed and named by the **deepest** position found in the
  Lichess opening table (so transpositions work; a later position can belong to another
  family, e.g. a Scotch Game reached from an Italian move order). Family = the name before
  `:`, variation = the rest; no match = "Unnamed".
- **Statistics** (`stats.py`): games, W/D/L, win rate, score = (W + D/2) / n, and performance
  = mean(actual − Elo expected) over games with both ratings. Intervals are 95%
  Wilson score intervals, which stay sensible for few games or identical results (0 of 2 gives
  0–66%, not 0–0%); draws make them slightly too wide. Performance uses the score's interval
  over those games minus the mean expected score. Chess.com's
  ratings are after the game, so the expectation is an approximation. The app shows
  performance as a rating difference (about performance rating minus own rating):
  gap(E + performance) − gap(E), where E is the mean expected score and gap(p) =
  −400·log10(1/p − 1) is the Elo gap that predicts score p, capped at ±800 like the FIDE table.
  The interval's ends go through the same conversion, which only grows, so its sign (and so
  the label) is the same in Elo as in score. Labels: "Strong" or
  "Needs work" only with at least `MY_GAMES_MIN_GAMES_FOR_LABEL` games and a performance
  interval entirely above or below 0. Otherwise the label says why: "Too few games" (under
  the minimum) or "No clear difference" (enough games, but the interval includes 0). Each
  label carries a one-sentence reason, e.g. "Can't tell from luck yet: +14 Elo, but it
  could be anywhere from −46 to +76 Elo".
- **Course traces:** a course "starts" at the position after the moves all its lines share
  (for `italian-game-white`, after 3.Bc4). A game that reaches that position (any move order)
  is followed through the course graph; the first move that leaves it, and is not a
  transposition back into the course, is a deviation by "me" or "opponent". Games that never
  reach the start are not counted (3.Bb5 instead of 3.Bc4 is a different opening, not a
  deviation). My deviations link to "Train this line"; uncovered opponent moves are listed as
  ideas for side lines. Nothing is added to content, and FSRS is never changed.
- **Train next:** at most three suggestions, each with its reason: repeated course
  deviations, openings labelled "Needs work", and repeated engine mistakes (at least two
  games). The top one of each kind comes first, then the rest by games affected.
- **Links to our courses:** each course is matched to the family named at its starting
  position (for `italian-game-white`, "Italian Game" after 3.Bc4), through
  `OpeningsService.course_openings`. In the opening table that family's name, and its
  variations' names, link to the course for the same colour; other openings are plain text
  with a **Details** button for the detail panel.
- **Board previews:** every named row carries `preview_fen`, the position its full name
  ("Family: Variation") first describes: the row with that exact name and the fewest moves
  in the CC0 opening table (`OpeningNames.first_moves`, `OpeningsService.opening_fen`).
  Hovering or focusing the row's name shows it, from the row's colour; Escape hides it.
  Unnamed games get no preview. The detail panel shows the same board beside its numbers.
- **White and Black badges** differ: light with a dark outline for White, dark for Black,
  and the word is always written.
- The page may grow to `--wide-content-width` (100rem) instead of the usual 72rem.
- The opening table and the games table never scroll sideways, and their text never wraps
  (a few cells have a deliberate second line, such as W/D/L under the score). The opening
  name takes the space left over (`max-width: 0` on its cell) and is cut short with an
  ellipsis, the full name in its tooltip; the games table drops the family every game in
  the panel shares. When the table has less than about 60rem (a container query, so the
  sidebar counts) each row becomes a labelled card.
- **Paging:** the opening table shows 10 families per page (`PAGE_SIZE` in
  `OpeningTable.tsx`); a family's variations stay on its page. Sorting or changing the time
  class returns to the first page. Previous and Next use `aria-disabled` at either end so
  focus is never lost.
- **Detail replaces the report:** **Details**, **Show opening** and the summary's opening
  names put the selection in the URL. While one is selected the report is hidden (not
  unmounted, so the table keeps its page, sort and opened families) and the detail takes its
  place, scrolled to the top with focus on its heading. **Back to all openings** or the
  browser's Back button shows the report again and returns focus to the button that opened
  the detail.
- Opening names and traces are cached in memory per game while the app runs.

### Engine check

- A background job with progress and cancel; result statistics never wait for it.
- Its own Stockfish process (one thread, `MY_GAMES_ENGINE_NODES` per position, hash cleared
  per search), separate from the trainer's engine. In a check of 60 invented games, an
  engine-judged trainer move took 2.3 s during the check versus 1.9 s idle (one sample each).
- Evaluates positions 0 to 20 of each game, cached in `position_evals` by position and node
  count, so shared opening positions are searched once (60 invented games: 161 searches,
  859 cache hits).
- My evaluation after move 10 (or at the end of a shorter game) is stored per game; mate
  scores are counted apart from the average; a game already over then has no evaluation.
- A mistake: my move within the first 10 moves whose evaluation drop exceeds
  `MY_GAMES_MISTAKE_LOSS_CP` (scores capped at ±1000 cp first, so walking into mate counts as
  one large loss). The engine's best move is never a mistake. Repeated mistakes are grouped
  by position and move.
- Games are checked once per node count; changing the setting checks them again. Until a
  game is checked, the page says "Not checked yet" instead of showing an empty value.

### API (`/api/my-games`)

| Method and path | Purpose |
|---|---|
| `GET /players` | Imported usernames with their latest import |
| `POST /imports` | Start an import (202, a job); 409 while a job runs; 422 bad username |
| `POST /players/{username}/analysis` | Start the engine check (202); 404, 409, 503 without engine |
| `GET /jobs/current`, `GET /jobs/{id}`, `POST /jobs/{id}/cancel` | Job progress and stop |
| `GET /players/{username}/report?time_class=` | Summary, openings, coverage, train next |
| `GET /players/{username}/opening?color=&family=&variation=&time_class=` | One opening |
| `DELETE /players/{username}` | Delete everything imported for a username |

Tests use invented fixture games and a fake HTTP transport and engine; nothing calls the live
API.

## Frontend

- React 19, strict TypeScript 6, Vite 8, React Router 8 (data router), TanStack Query 5.
- `src/app/routes.tsx` defines every route once; the browser router and the tests both use it.
  Routes: `/`, `/openings`, `/openings/:courseId`, `/openings/:courseId/train/:lineId?`
  (`?mode=learn|practice`, unknown values fall back to `learn`), `/openings/play`,
  `/openings/analysis`,
  `/openings/:courseId/mixed`,
  `/review`, `/tactics`, `/puzzles`, `/endgames` ("Coming soon"), `/settings`, `/sources`,
  and a 404 page. A route error boundary prevents blank screens.
- **API types are generated**: `make gen-api` exports the backend's OpenAPI schema to
  `frontend/openapi.json`, and `openapi-typescript` turns it into
  `src/shared/api/schema.d.ts`. Both are committed; CI regenerates them and fails on a diff.
- `src/shared/api/client.ts` turns the shared error format into an `ApiError` with the
  backend's `code`, and also covers network failures and non-JSON failures.
- Layout: a vertical sidebar (logo and name, navigation, theme switch at the bottom) beside
  the page. Below 48rem it becomes a top bar with the navigation wrapping underneath.
- Themes: CSS variables; `data-theme` on `<html>` is set from the user's choice (stored in
  `localStorage`) or the OS setting. Before JavaScript runs, a `prefers-color-scheme` media
  query applies the same colours, so there is no inline script (which the CSP forbids). The
  theme switch (`ThemeSwitch`) is three icon buttons (light, dark, system) built from native
  radio inputs, so arrow keys and screen readers work without custom code.
- Accent: brand green `#3bbb8e` (`--color-accent`) for fills and indicators. Text and focus
  rings use `--color-accent-text`, which is the same green in dark mode but a darker
  `#1b7a58` in light mode, because `#3bbb8e` on white is only about 2.4:1.
- Accessibility: skip link, visible `:focus-visible` outline, current page marked by a bar,
  a tint and bold text (no underline, never colour alone), status messages with text and a
  symbol.
- nginx sends a strict Content-Security-Policy (`default-src 'self'`), `nosniff`,
  `no-referrer` and `DENY` framing; hashed assets are cached for a year, `index.html` never.
- **Board** (`shared/board/`): `react-chessboard` 5 for display, `chess.js` for legal moves
  only. Moves can be made by drag, by click (select, then target; legal targets are marked),
  or by typing SAN or UCI in the "Type a move" field, which is also the keyboard and
  screen-reader route. Promotions ask for the piece on the promotion square. While the
  opponent is to move, the same gestures prepare one **premove** (`usePremove.ts`): it may go
  to any square the piece could reach on an empty board, is played as soon as it is the user's
  turn if it is legal then, and is cancelled by Escape, a click elsewhere, a right click, or a
  judged mistake. The right mouse button marks squares and draws arrows. A king in check is
  highlighted. The board is a shared component, so tactics can reuse it. Its piece images come with `react-chessboard` (MIT licence).
- Course list (side filter "All / White / Black", search by name or ECO code, whole cards
  are links) and course page (back button, summary, a tree of lines with Learn and Practice
  buttons, each line's status, lines learned, and a Mixed practice button).
- Visual style: cards and panels with 12 px corners and soft shadows, chips for facts,
  badges for provenance and status. **No underlined text links**: navigation uses buttons,
  cards, pills, badges and back buttons with an arrow icon. Labels are written out so nothing
  needs truncating.

## Tooling and CI

- Python: uv 0.14 with `uv.lock`, Ruff (lint + format with tabs; W191/E111/E114/E117 off
  because they assume spaces), mypy strict with the pydantic plugin, pytest with `httpx2` (the
  client Starlette's test client now recommends).
- Frontend: ESLint 10 flat config with typescript-eslint `strictTypeChecked`, React Hooks and
  React Refresh rules; Prettier with tabs; Vitest 5 + React Testing Library + jsdom.
- TypeScript is pinned to 6.0 because typescript-eslint does not support TypeScript 7 yet.
- `Makefile` runs everything in containers (`--build` keeps images in step with lockfiles).
- GitHub Actions (`.github/workflows/ci.yml`): backend checks (with Stockfish installed),
  frontend checks and build, content validation plus content-tool lint, types and tests, API
  type drift check, and `docker compose build`. The engine check is not run in CI: its
  reports are reviewed and committed by the author.

## Decision log

Decisions made with the owner on 2026-12-22, overriding the original prompt where they differ:

1. `move_sources` list with increasing `up_to_ply` covering the final move; no AI-invented
   moves; shorten uncovered lines.
2. Reaching a later position of the same line is `expected` (re-sync). New `move_order`
   result, checked after `known_mistake` and before `playable`; not a mistake; `unknown`
   without the engine.
3. Review mode offers only Take back on `side_line`; not a mistake.
4. "Failed" means giving up or using "show move".
5. `judge-move` returns `opponent_reply` and remaining candidate lines, including the
   opponent's first move when the trained side is Black. The API stays stateless.
6. Lichess openings TSV stored in `content/` with its source commit; named openings still show
   the engine result when the move loses more than 50 cp.
7. Engine: one thread, fixed nodes, hash cleared between positions, time limit only as a
   safety stop, never cache cut-off results.
8. Branch points are computed from moves, not stored.
9. Generated files are formatted by Prettier; npm writes lockfiles with tabs (it follows
   `package.json`).
10. `LICHESS_TOKEN` in `.env` only (owner adds it), never printed, logged or committed.
11. Content licence is decided in Phase 2 after checking sources; code is GPL-3.0-or-later.
12. Debian's Stockfish package is used (verified on arm64); hot reload uses normal file
    watching.

Phase 2 decisions (made while building it; open to review):

13. Content is CC BY-SA 4.0 because paraphrased Wikibooks text may count as an adaptation;
    the Lichess TSV data stays CC0.
14. The White Italian repertoire answers 3...Nf6 with 4.d3, the most common move according to
    Wikibooks. 4.Ng5 lines are left for a Black course.
15. The explorer tool requires a token for both databases, although the masters endpoint
    answered without one when checked.

Phase 3 decisions (approved by the owner; 16 and 17 explicitly):

16. `known_mistake` is checked before `other_opening`: the name table names the listed
    mistake 4.Bxf7+ ("Jerome Gambit").
17. More generally, course content beats the name table: a position of another course stays
    before `move_order`, but a name from the table comes after it.
18. White's first move for a Black course comes from `POST /api/openings/opponent-move`
    instead of a `judge-move` request without a move, so `judge-move` always judges a move.
19. "Continue there" uses the `progress` sent with the `side_line` answer (no second request).
20. Live judging uses 300,000 nodes per search (about 1 s each on the M2); the content check
    keeps 2,000,000.
21. The evaluation bar uses its own endpoint (`POST /api/analysis/evaluate`) outside the
    openings module, so tactics and endgames can reuse it. It shares the analyzer and the
    live-judging limits.
22. Notation in prose is detected with a regular expression rather than marked up in the
    content, so existing texts work unchanged; content may still use `**bold**`.

Phase 4 decisions (approved by the owner):

23. Progress learns item names through an item registry in `core/items.py` instead of the
    frontend joining ids with course data, so the dashboard needs one request and progress
    never imports the openings module.
24. Lines enter review only after a practice, mixed or review attempt; Learn attempts are
    stored but never rated. FSRS defaults are used, so a newly practised line comes back
    after 10 minutes, then after days.
25. "Learned" means FSRS has moved the line to long-term review (state `Review`).
26. Mixed practice picks the opponent's line uniformly at random among the lines through the
    position (so branches with more lines come up more often), and lines ending at the
    position are candidates too.
27. Settings are stored in the database; the light/dark theme stays in `localStorage`
    because it must apply before the first request.
28. Reset asks for confirmation in the page (an inline step that moves focus to the confirm
    button), not with a modal dialog.


Decisions on adding My Games (from the owner); Phase 5 decisions approved by the owner:

29. A new Phase 5, My Games; Content becomes Phase 6 and Polish Phase 7.
30. The offline rule gets one exception: the backend calls `api.chess.com` when the owner
    presses Import. `CHESSCOM_CONTACT` (in `.env` only) is **optional**; when set it goes into
    the User-Agent, otherwise a plain app User-Agent is sent.
31. One background job at a time (import or engine check), in a daemon thread with an
    in-memory state; a job that is running when the app stops is lost, but everything it
    already stored stays. A cancelled import stores the games it has matched so far.
32. Opening names and course traces are recomputed from content (and cached in memory), not
    stored, so the database never copies content and new content applies to old imports.
33. A course is entered at the position after its lines' shared moves; earlier differences
    are another opening, not a deviation.
34. The report uses the latest import's N, time class and rated filter, even if more games
    are stored from earlier imports.
35. Engine mistakes come from differences between neighbouring position evaluations (one
    search per position, cached), not from two searches per move as in live judging; this
    is cheaper and lets positions be shared across games.
36. "Not enough evidence" is split into "Too few games" and "No clear difference" (owner's
    request after a real import, where openings with over 100 games had intervals spanning
    0 and the old wording suggested more games alone would settle it).
37. A name's preview is the shortest move sequence the opening table lists for that exact
    name, not the position the player's games reached: games in one row can reach the name
    by different orders, and the table is the source that defines the name.
38. The opening detail replaces the report instead of appearing below it: below a long
    table (500 games gave about 60 openings) it opened far out of sight and the buttons
    seemed to do nothing. The table is paged for the same reason (owner's request).

Phase 6 decisions (approved by the owner):

39. Courses are written and reviewed one at a time; each gets a course report in
    `content/reports/courses/<course>.md` with the real line count and the replies left out
    for lack of a source.
40. Lines end on the trained side's move (owner's request). The opponent's last move is
    kept; when no source lists the answer, the line ends with one engine move (decision 42).
41. A move source may continue past the line (a row or page title that starts with the
    line's moves), so a line can stop on the trained side's move before its source ends.
    Before this, every source had to end exactly where the line ended.
42. Owner's decision: a line's final trained-side move may come from Stockfish (source
    `stockfish`) when no reference source lists it. It is limited to that one move, found
    with the content-check limits (`engine-best`), confirmed by `engine-check`, and shown in
    the app as the engine's choice. It amends source rule 1 in CLAUDE.md.
43. The top three continuations at the end of a line are computed live by the app's engine
    (`/api/analysis/top-lines`), not stored in content: the content stays engine-independent
    and the analysis works for every line, including future courses, without authoring.
    MultiPV splits the node budget, so these lines are shallower than a single search.
44. View mode opens at the end of the line (the owner asked to see an opening without
    replaying it) and is a page mode, not a training mode: it is not a `TrainingMode`, so it
    can never reach the attempt or review code.
45. `italian-game-black` (owner's choice of second course) answers 3.Bc4 with 3...Bc5 only,
    one Black move per position, and covers White's fourth-move choices instead of Black's.
    Where the engine's final move differs from a move Wikibooks prefers (7.Kf1 d5, 6.Bg5 h6
    in the Canal Variation), the line keeps the engine move, as rule 1 requires, and the
    source's alternative appears in a sourced explanation.
46. `queens-gambit-declined-black` (owner's choice) plays the Orthodox Defence with 6...Nbd7
    and Capablanca's freeing ...dxc4, ...Nd5 and ...e5, because the Lichess table has rows for
    it that end on Black's move; the Lasker and Tartakower defences (6...h6) would have
    conflicted with it in the same position. Where an engine final move would give Black a
    second move in a position another line already reaches (5.Nf3 h6 against 5...O-O in the
    3.Nf3 order), the line is left out and covered by transposition instead.
47. The last five courses were written in one batch, because the owner asked for the rest of
    the openings together. This replaces the one-at-a-time rule in decision 39; each course
    still has its own report and commit. With the extra `queens-gambit-declined-black` there
    are eight courses instead of the seven first planned.
48. The London courses stay below the 15-line minimum (11 and 7 lines). The opening table and
    the Wikibooks page tree hold few London lines beyond Bf4, and lines are never padded.
49. The three large courses have 28 or 29 lines. Sourced candidates beyond that were cut to
    stay near the target of about 25; the course reports list them.
50. A sourced line is shortened when its last sourced moves fail the engine check: the
    Noteboom line ends before 8.axb5, which loses 91 cp. An engine move that only changes the
    subject of a course (1...d5 2.Nf3 c6 3.c4 in the London course) removes the line.

Phase 7 decisions (51 to 54 from the owner; the rest approved by the owner):

51. A new Phase 7, Random play; Polish becomes Phase 8.
52. As White the user opens freely with any repertoire move. The app does not name a target.
53. The bot leaves the repertoire in about one game in four. Only completed repertoire lines
    affect reviews.
54. The questions about key factors and plans are written for one course first
    (`italian-game-white`) and reviewed before the others get them (all have them since
    decision 86).
55. "Why" and "how to play" are asked whatever the evaluation: by the engine reports only 23 of
    154 lines end at +0.5 or better for the user.
56. A surprise is an engine-chosen plausible move, not a random legal one, which would mostly be
    a pointless blunder. It is never presented as theory.
57. ECO codes are shown on the course page only; the course list still finds courses by code.
58. The user may play any legal move in a random game, also a bad one (owner's request). The app
    says what it costs instead of blocking it, and the game then no longer affects reviews.
59. In an opening the user chose, the bot's replies come from the CC0 opening table, checked by
    the engine, so it plays that opening and not just engine moves. No move is invented.
60. Hints exist in random play too (owner's request; the first version had none). They count
    against the result, so a remembered game and a helped one stay different.
61. A move that loses more than 50 cp is a mistake whatever its opening is called, in random play
    and in the line trainer (owner's request). This replaces the earlier rule that a named
    opening never counts.
62. Random play does not interrupt the game for a cheap move outside the courses; it is told at
    the end (owner's request). The name of the opening so far is always visible, which replaces
    the first version's rule of naming nothing before the end.
63. How often a surprise comes is chosen per game on the Openings page and sent with every
    request, so it replaces the setting `PLAY_SURPRISE_RATE`.
64. One premove at a time, not a queue: the opponent makes one move, and a queue would mostly
    run into judged mistakes. A promotion by premove always makes a queen.

Phase 9 decisions (from the plan the owner started; approved by the owner):

65. The 14 courses of batch 1 were written in one go, because the owner asked for all of them
    without a stop between courses. Each still has its own report and commit. The nine courses
    of batch 2 followed in the same way. They stay below the 15-line minimum (7 to 13 lines),
    an exception the owner accepted, because the sources hold no more lines.
66. Only the choice of openings was compared with chessigma.com. No line, move choice or text
    was taken from there.
67. Lines were chosen by rule: one trained move per position, then the sourced opponent moves,
    cut to 25 lines. The explorer was not used, so the choice is not ranked by popularity.
68. A listed mistake that loses less than 80 cp is removed, even when Wikibooks warns against it
    (for example 3...Nxe4 in the Petrov, which loses 13 cp). The warning may stay as a note.

Phase 10 decisions (69 to 75, 84 and 85 from the owner; the rest open to review):

69. Random play has two modes: Rated never interrupts, Training does and has no rating.
70. In random play theory wins over the engine unless the move is a listed mistake. This replaces
    decision 61 there; the line trainer keeps decision 61.
71. Bot replies come from the courses and the stored table only. The app still makes no Lichess
    calls.
72. The user can block single replies and whole openings.
73. One rating each for White and Black. The questions stay and do not count.
74. Surprises are mostly traps that beginners really fall for and sometimes plain blunders. This
    replaces the "plausible" surprise of decision 56 and the limits of decision 63.
75. Traps are found in Lichess games of players rated below 1200. For this, explorer games may be
    the source of a trap's moves and trap files may store measured popularity. Courses keep the
    stricter rules (`CLAUDE.md`, Sources and trust).
76. The explorer has the bands 0 to 999 and 1000 to 1199, so the range the owner asked for (600 to
    1200) became "below 1200".
77. Uneven results only point to candidates; the engine decides, because a side can also score
    badly for reasons that have nothing to do with the last move.
78. The rating uses a fixed opponent strength and not the difficulty of the opening, because there
    is no data for the latter.
79. The score counts lost winning chances, not centipawns: 100 cp matter in an equal position and
    hardly at all in a won one.
80. Shares are counted over all games in a position, not over the moves the explorer lists (about
    12), which would overstate them by up to a sixth.
81. Some famous traps are missing because beginners do not fall into them often enough, or hardly
    ever reach them: 2.Qh5 Nc6 3.Bc4 (8% fall for it), the Budapest trap with ...Ngxe5 (205
    games) and the Siberian Trap (13 games). Scholar's Mate is there in the move orders that work.
82. The analysis is a mode inside the page and not a separate page for a running game, so that no
    game state has to survive a page change. Only the empty board has its own address.
83. Analysing a rated game before its end takes it out of the rating instead of being forbidden: the
    owner asked for it at any step, and a rating with help would mean nothing.
84. The question "What matters most here?" became "What are your advantages?" with several answers
    (owner's request). The lists were written again from counted facts (pieces developed, centre
    pawns, attacked squares, material). A list of `arguable` advantages counts neither way, because
    many cases are a matter of opinion.
85. A blocked reply takes effect in the running game (owner's request; before, it was the next one).
86. Every line has questions now, and every new course must bring them and a trap (owner's
    request). The validator enforces it, because a rule that only stands in a document is
    forgotten. This ends the one-course pilot of decision 54.
87. "No clear advantage" is an answer of its own. In many lines, above all Black's, the trained side
    has only reached equality, and asking for an advantage there would teach something false.
88. A course without a trap needs a written reason instead of a weaker trap: the limits stay the
    same for all. So far only `queens-gambit-declined-black` has one.
89. The search for one course found a trap for few courses, because it only looks where results are
    clearly uneven and spends few requests. For the others, known ideas were measured with
    `check-trap`. Some of these traps start with a move the course does not recommend; they still
    help, because users leave the course in random play.
