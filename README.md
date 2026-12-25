# Chess Trainer

A local web app for training chess openings: learn a repertoire line by line, practise it,
and review lines when they are due. Tactics, puzzles and endgames have a place in the app but
are not built yet.

It runs entirely on your own machine, works offline once built, and has no accounts. (My
Games contacts Chess.com only when you press Import; imported games then work offline.)

> **Status:** Phase 6 (Content): all eight courses are written and the last ones await
> review. They cover the Italian Game, the London System and the Sicilian Defence for both
> sides, the Queen's Gambit for White and the Queen's Gambit Declined for Black (154 lines).
> Lines can be learned, practised one by one or mixed, and reviewed when they are due (FSRS).
> Phase 7 (Random play) is built and awaits review: a bot plays random openings from the
> courses, leaves them as often as you choose, and asks you to evaluate the final position. You
> can ask for hints, play another opening on the way, or jump to a new random one at any time.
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
