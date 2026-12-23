# Architecture

How the chess trainer is built and why. Sections marked *(planned)* describe agreed designs
that are not implemented yet; the phase that builds them is named. Where this document differs
from the original project prompt, this document wins (see [Decision log](#decision-log)).

## Phase status

| Phase | Scope | Status |
|---|---|---|
| 1 Foundation | Repository, Docker, tooling, app shell, health check | Done (merged) |
| 2 Content pipeline | Schema, validator, source import, engine check, `italian-game-white` (1 main + 4 side lines) | Built; engine check of the content not yet run (Docker memory) |
| 3 Trainer | Board, Learn and Practice, all judging results, end-of-line explanations | Not started |
| 4 Progress | Attempts, FSRS review, dashboard, mixed practice, settings, sources page | Not started |
| 5 Content | Seven courses, one at a time, with reports | Not started |
| 6 Polish | Accessibility, end-to-end test, README screenshots, review against the prompt | Not started |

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
    export_openapi.py   prints the OpenAPI schema (used by `make gen-api`)
    core/           config, database + migrations, error format, logging
    chess_core/     chess logic shared by all training modules: positions.py, engine.py
    modules/
      openings/content/  content schema, loader, validator, position graph, catalog
      tactics/ puzzles/ endgames/   README placeholders
  migrations/       Alembic; run automatically at startup
  tests/
frontend/           React + TypeScript (Vite), lockfile package-lock.json
  nginx/            production server config
  openapi.json      schema exported from the backend (input to type generation)
  src/
    app/            routes, layout, providers, error and 404 pages
    features/       one folder per area: openings, review, dashboard, coming-soon, settings, sources
    shared/         api client and generated types, theme, UI components (board from Phase 3)
content/            DATA ONLY: course YAML, source data, engine reports (see CONTENT_GUIDE.md)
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

Judging thresholds are added here in Phase 3.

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
- When content is valid, its detail counts courses and lines, e.g. `1 course, 5 lines`.

Docker health checks: the backend checks `/api/health`; nginx checks its own `/healthz`, and
Compose starts nginx only after the backend is healthy.

### Database

- SQLite on the named volume `chess-data` at `/data`. The image creates `/data` owned by the
  non-root user, so a new volume gets the right owner.
- Alembic migrations with `render_as_batch=True`, because SQLite cannot alter most columns in
  place.
- Phase 1 ships only the baseline revision (no tables). The database stores user data only and
  refers to content by string IDs.
- *(planned, Phase 4)* Tables keyed by `item_type` + `item_id` (e.g. `opening_line`,
  `italian-game-white/giuoco-piano-main`), so other training types need no redesign.

## Content

The data format and the authoring workflow are described in
[CONTENT_GUIDE.md](CONTENT_GUIDE.md); this section covers how the code handles it.

- `content/openings/<course-id>/course.yaml` and `lines/<line-id>.yaml`, YAML with a
  `schema_version`. Pydantic models in `modules/openings/content/schema.py` define the shape;
  unknown keys are errors, so typos never pass silently.
- **`move_sources` is a list** of `{id, locator, up_to_ply}` with strictly increasing
  `up_to_ply`, the last one covering the final move. Locators are checked against the source:
  a Lichess locator `"<ECO> <name>"` must name a row that lists exactly the covered moves; a
  Wikibooks locator is a page title whose moves must equal the covered moves.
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

A course with errors is left out of the catalog. The app still starts, and the health check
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
  flagged.
- Mate scores are converted with a fixed `MATE_SCORE_CP` so losses can be compared.
- **Content engine check** (`tools/content/engine_check.py`): evaluates every trained-side
  move, every listed mistake and every punishing-side move in a refutation. It flags line and
  refutation moves losing more than 80 cp and mistakes losing less than 80 cp. Results are
  cached in `tools/content/.cache/engine/`, keyed by engine name, nodes, threads, hash,
  position and move. Reports go to `content/reports/engine/<course>.{md,json}` and record
  the engine version, node count, depth and scores.
- *(planned, Phase 3)* The same session is used for live judging.

## Content tools (`tools/content/`)

A command-line tool run in the `tools` Compose service (profile `tools`). The service uses
the backend dev image with `/repo` mounted, so the tool reuses the backend's schema,
validator and engine code without copying them.

| Command | Make target |
|---|---|
| `validate` | `make validate-content` |
| `engine-check [COURSE]` | `make engine-check COURSE=...` |
| `import-lichess-openings --commit SHA` | `make content-tool ARGS="..."` |
| `names`, `wikibooks`, `explorer` MOVES | `make content-tool ARGS="..."` (authoring lookups) |

- HTTP requests use a generic User-Agent with no personal details, at most one request per
  second. They wait and retry on 429/503 (honouring `Retry-After`) and on connection errors.
  Responses are cached on disk. Error messages never include request headers.
- `LICHESS_TOKEN` is passed only to the `tools` service and only from `.env`. It is sent in a
  header, never in a URL, and is never printed, logged or cached. Without it the explorer
  command explains what to do and the other commands work normally.

## Move judging *(planned, Phase 3)*

`POST /api/openings/judge-move` is **stateless**. The request carries the course, mode,
current line, the moves played so far and the new move. The backend checks, in this order:

| # | Result | Condition | Counts as mistake |
|---|---|---|---|
| 1 | `expected` | The next move of the current line, **or** a move that reaches a later position of the same line (then re-sync to that point) | No |
| 2 | `side_line` | Reaches a position in another line of this course | No |
| 3 | `other_opening` | Reaches a position in another course, or a named position in the Lichess openings data | No |
| 4 | `known_mistake` | Listed in the content | Yes |
| 5 | `move_order` | One of the trained side's later moves in this line, not a listed mistake or a move into another line, and engine loss ≤ 50 cp. Message: "Right idea, but this line plays X first", then Take back | No |
| 6 | `playable` | Not in content; engine loss ≤ 50 cp | No |
| 7 | `engine_mistake` | Not in content; engine loss > 50 cp | Yes |
| 8 | `unknown` | Not in content and the engine is unavailable (also replaces `move_order` when the engine is unavailable) | No |

- Where several lines match, prefer the main line, then `line_order`.
- Being a named opening does not make a move good: for `other_opening`, the engine result is
  also shown when the move loses more than 50 cp.
- Engine results state only what the engine shows (material, mate, evaluation change).
- **Review mode:** `side_line` offers only "Take back" (no "Continue there"), so a due line
  cannot be dodged. It does not count as a mistake.
- **Opponent moves:** the response includes `opponent_reply` (the move the app plays next, if
  any) and the remaining candidate lines. When the trained side is Black, the client asks for
  the opponent's first move with an empty move list, so the backend also decides White's
  first move.
- Thresholds, engine limits and the opponent's delay are configuration, not constants.

## Progress and review *(planned, Phase 4)*

Each line is one FSRS review item (PyPI `fsrs`). Mapping:

| Outcome | Rating |
|---|---|
| Failed (gave up, or used "show move"), or more than two mistakes | Again |
| One or two mistakes | Hard |
| No mistakes, but a hint was used | Hard |
| Clean | Good |

Learn mode does not affect scheduling. After switching to a side line, the line actually
finished is the one credited.

## Frontend

- React 19, strict TypeScript 6, Vite 8, React Router 8 (data router), TanStack Query 5.
- `src/app/routes.tsx` defines every route once; the browser router and the tests both use it.
  Routes: `/`, `/openings`, `/openings/:courseId`, `/openings/:courseId/train/:lineId?`
  (`?mode=learn|practice`, unknown values fall back to `learn`), `/openings/:courseId/mixed`,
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
- *(planned, Phase 3)* `react-chessboard` for display and `chess.js` for legal-move
  interaction; the board is a shared component so tactics can reuse it.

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
