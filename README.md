# Chess Trainer

A local web app for training chess openings: learn a repertoire line by line, practise it,
and review lines when they are due. Tactics, puzzles and endgames have a place in the app but
are not built yet.

It runs entirely on your own machine, works offline once built, and has no accounts. (My
Games contacts Chess.com only when you press Import; imported games then work offline.)

> **Status:** 31 opening courses with 531 lines: 17 for White (275 lines) and 14 for Black (256
> lines).
> Lines can be learned, practised one by one or mixed, and reviewed when they are due (FSRS).
> In random play a bot plays random openings from the courses, sometimes with one of 47 traps
> beginners fall for or a blunder to punish (redesigned in Phase 10, awaiting review). Rated
> games change your rating and never interrupt you; Training stops at mistakes and gives hints.
> Every game ends with questions about the position (how you stand, your advantages, the plan)
> and a review of each move against theory and the engine. You decide which replies and openings the bot must not play, at any time.
> "Analyse" opens the position on a free board at any step, with theory and the engine.
> My Games imports your Chess.com games and reports your openings, results, engine-found
> early mistakes and what to train next. See
> [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#phase-status).

## Quick start

Requirements: Docker Desktop (Apple Silicon or any arm64/amd64 machine). Give Docker at least
4 GB of memory if you want to run the linters in containers.

```sh
docker compose up --build
```

Then open <http://127.0.0.1:8080>. The footer shows whether the server and the chess engine
are running. Your progress is kept in the Docker volume `chess-data`; `docker compose down`
keeps it, `docker compose down -v` deletes it.

Optional settings (port, log level, a contact for Chess.com's User-Agent) go in `.env`; copy
`.env.example` to start. My Games is not affiliated with Chess.com.

## Development

| Command | What it does |
|---|---|
| `make dev` | Hot reload: frontend at <http://127.0.0.1:5173>, backend reloads on change |
| `make test` | Backend, content-tool (pytest) and frontend (Vitest) tests |
| `make lint` | Ruff, mypy, ESLint, Prettier check, TypeScript |
| `make format` | Format all code |
| `make gen-api` | Regenerate frontend API types after changing the backend API |
| `make up` / `make down` | Start or stop the app in the background |
| `make validate-content` | Check all opening content |
| `make engine-check` | Evaluate the content with Stockfish and write reports |

All commands run inside containers, so only Docker is needed. API documentation is served at
<http://127.0.0.1:8080/api/docs> while the app runs.

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): how it is built, agreed designs and decisions
- [CLAUDE.md](CLAUDE.md): rules for working on the repository
- [docs/CONTENT_GUIDE.md](docs/CONTENT_GUIDE.md): how to add or change an opening
- [content/SOURCES.md](content/SOURCES.md): where the content comes from

## Licence

Code: [GPL-3.0-or-later](LICENSE) (it uses python-chess, which is GPL-3.0-or-later).
Opening content in `content/`: CC BY-SA 4.0, with the Lichess opening tables under CC0; see
[content/LICENSE.md](content/LICENSE.md).
