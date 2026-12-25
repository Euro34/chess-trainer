# CLAUDE.md

Lasting rules for working on this repository. Read this and `docs/ARCHITECTURE.md` before
changing anything. Where these files differ from the original project prompt, these files win.

## The project

A local web app for training chess openings (later also tactics, puzzles and endgames).
Original design, text and code: never copy text, artwork, mascots or course content from
Chessigma, Chessable, Chess.com or copyrighted books.

The owner is a computer engineering student who wants to learn from the project: at the end of
each phase, briefly explain the main design decisions, and say plainly when you are unsure.

## How to work

- Work one phase at a time (phases and status: `docs/ARCHITECTURE.md`). At the end of a phase:
  run all checks, commit, explain how to try it, then **stop** until the owner says to continue.
- A phase is done when `docker compose up --build` works from a clean checkout, lint and tests
  pass, content validates, and the documentation matches the code.
- If a requirement cannot be met, say so. **Never fake data, sources, test results or engine
  output.** Report checks that could not run as not run, with the reason.
- Check current documentation for library versions and APIs instead of relying on memory.
- Do not build empty abstractions for the future. A route, a blank page and a README are
  enough for placeholder modules.

## Git

- One feature branch per phase (`feat/phase-N-...`), small commits, Conventional Commits.
- Merge into `main` only after the owner approves the phase.
- Remote `origin` is `git@github.com:Euro34/chess-trainer.git`. **Push only when the owner
  asks. Approving a phase is not permission to push.**
- Never commit `.env`, databases, build output or tokens.

## Running

Everything runs in Docker on an Apple Silicon Mac (arm64 images only).

| Command | What it does |
|---|---|
| `docker compose up --build` / `make up` | App at http://127.0.0.1:8080 |
| `make dev` | Hot reload, frontend at http://127.0.0.1:5173 |
| `make test`, `make lint`, `make format` | Checks, inside containers |
| `make gen-api` | Regenerate frontend API types after changing backend schemas |
| `make validate-content`, `make engine-check` | Content tools (from Phase 2) |

Docker Desktop needs enough memory for type-aware ESLint and a cold mypy run (about 2 GB
free; 4 GB total is comfortable). With less, those processes are killed (exit 137).

## Hard requirements

- One local user, no login. Published ports bind to `127.0.0.1` only.
- Works offline once built. The running app never calls an AI model or an external API,
  with one exception: My Games calls the Chess.com Published Data API (`api.chess.com` only)
  when the owner presses Import. Everything already imported works offline.
- Opening content lives in `content/` as data. Adding an opening means adding data files,
  never a code change.
- Containers run as non-root where practical and have health checks.

## Architecture rules

- `content/` is data only, mounted read-only at `CONTENT_DIR`. Nothing in it may depend on
  program code, so it can move to its own repository.
- The database stores only user data (attempts, review state, settings), referring to content
  by stable string IDs. It never copies content.
- Dependencies point one way: router -> service -> repository. `app/chess_core` knows nothing
  about FastAPI, the database or any training module.
- Modules never import each other's internals. A tactics module must be able to reuse
  `chess_core`, the shared board and the progress system.
- Progress records use `item_type` + `item_id` (e.g. `opening_line`).
- The backend is the single authority on judging moves and on the opponent's replies. The
  frontend uses `chess.js` only for interaction and display.
- The API is stateless: every judging request carries everything needed to answer it.
- Every API error uses `{"error": {"code", "message", "details"}}`.
- Frontend API types are generated from the OpenAPI schema; CI fails if they are stale.

## Sources and trust (these matter more than having many lines)

1. **Every move needs a source. AI never invents an opening line.** Sources: the CC0
   `lichess-org/chess-openings` dataset, Wikibooks "Chess Opening Theory", and the Lichess
   Opening Explorer (tools only, for popularity). If no source covers the rest of a line,
   end the line earlier. Lines end on the trained side's move: when no source lists the
   answer to the opponent's last move, add **one** final move from Stockfish (source
   `stockfish`, its best move at the content-check settings), never invented. The app marks
   it as the engine's choice, and `make engine-check` flags it if it is not the best move.
   Exception: the moves of a trap (`content/traps/`) may come from explorer games.
2. Explanations come from Wikibooks where a page supports the **whole** claim: paraphrase in
   original words, store the exact URL and retrieval date, mark `origin: sourced`.
3. AI may fill gaps in explanations only, marked `origin: ai`. Never attach a source to a
   claim it does not make; split mixed texts or mark them `ai`.
4. Check every line with Stockfish (settings in `docs/ARCHITECTURE.md`). Flag trained-side
   moves losing more than 80 cp and listed "mistakes" losing less than 80 cp. Keep a known
   gambit only if its text honestly states the risk.
5. The engine supports tactical claims only. Never call AI text "verified".
6. Never invent popularity numbers, quotes, URLs or attributions. Only trap files store
   popularity: measured in the explorer, with the number of games, the players and the date.
7. Record each source's current licence in `content/SOURCES.md` and the resulting content
   licence in `content/LICENSE.md`. Code is GPL-3.0-or-later (python-chess is GPL).
8. `LICHESS_TOKEN` lives only in `.env`, is used only by `tools/content`, and is never
   printed, logged, committed or passed to the app containers. Never ask for it in chat.
   Cache explorer responses and respect rate limits.
9. Courses aim for about 25 lines (at least 15) but are never padded. Report real counts.
   **A new opening always comes with its quizzes and a trap:** every line that does not end the
   game has a `quiz` (advantages and plan), and at least one trap passes through the course's
   starting position. If a search (`find-traps COURSE`) finds no trap within the limits of rule
   10, `no_trap_reason` in `course.yaml` says what was searched; never bend the limits or the
   numbers. `make validate-content` reports an error when any of this is missing.
10. A trap needs at least 500 games by players below 1200, at least 25% of them choosing replies
    that lose 150 cp or more, and a trap move that costs at most 150 cp. A trap without a known
    name gets a plain description, never an invented name.

## Random opening practice

- Theory comes before the engine: a listed mistake or a fall into a trap first, then course
  moves, then the opening table, and the engine only for the rest.
- A rated game gives no verdicts and no hints before it is over. Training has no rating.
  Opening the analysis during a rated game turns it into a training game, after a warning.
- Ratings are calculated by the backend from a game it replays itself. They are never presented
  as comparable with Chess.com or Lichess, and a game that could not be judged is not rated.
- The bot never plays a reply or an opening the user has blocked.

## My Games (Chess.com import)

- Calls only `https://api.chess.com/pub/...`, one request at a time, only on Import. Validate
  the username before putting it in a URL. Use ETag / If-None-Match; handle 304, 404, 410
  and 429 (back off on 429).
- `CHESSCOM_CONTACT` is optional. It lives only in `.env` and is used only for the
  User-Agent sent to Chess.com. Never commit, print or log it, and never ask for it in chat.
- The page says the app is not affiliated with Chess.com. Never copy Chess.com's piece
  designs, board colours, sounds or move-classification icons.
- Name openings from our stored Lichess data by replaying the game, never from Chess.com's
  `eco` field. Label openings "Strong" / "Needs work" only with enough games and an interval
  that excludes 0 (limits in configuration); otherwise "Too few games" or "No clear
  difference".
- Imported games never change FSRS review data, and never add content automatically.
- Tests use small invented fixture games and never call the live API.

## Code standards

- **Tabs** for indentation in Python, TypeScript, CSS and JSON (Ruff `indent-style = "tab"`,
  Prettier `useTabs`). YAML uses two spaces. `.editorconfig` is the reference.
- Readable code first: clear names, small functions, full type hints, no dead code, no magic
  numbers (named constants or configuration). Comments explain why, not what. Public Python
  functions have short docstrings.
- Strict typing: mypy `strict`, TypeScript `strict` plus `noUncheckedIndexedAccess` and
  `exactOptionalPropertyTypes`, typescript-eslint `strictTypeChecked`.
- Test move judging, content validation, transpositions, FSRS mapping and API errors
  thoroughly. Accessibility: keyboard use, visible focus, good contrast, never colour alone.
