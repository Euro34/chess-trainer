# Every target runs in Docker, so only Docker is needed on the host.
COMPOSE := docker compose
DEV := docker compose -f docker-compose.yml -f docker-compose.dev.yml
BACKEND := $(DEV) run --rm --no-deps -T --build backend
FRONTEND := $(DEV) run --rm --no-deps -T --build frontend
TOOLS := $(DEV) --profile tools run --rm --no-deps -T --build tools

.PHONY: help up down dev test test-backend test-frontend test-tools lint lint-backend \
	lint-frontend lint-tools format gen-api validate-content engine-check content-tool

help: ## List targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-18s %s\n", $$1, $$2}'

up: ## Build and start the app at http://127.0.0.1:8080
	$(COMPOSE) up --build -d
	@echo "Chess Trainer: http://127.0.0.1:$${APP_PORT:-8080}"

down: ## Stop the app (your progress stays in the chess-data volume)
	$(DEV) down

dev: ## Start with hot reload at http://127.0.0.1:5173
	$(DEV) up --build

test: test-backend test-frontend test-tools ## Run all tests

test-backend:
	$(BACKEND) pytest

test-frontend:
	$(FRONTEND) npm test

test-tools:
	$(TOOLS) python -m pytest -q -p no:cacheprovider tools/content/tests

lint: lint-backend lint-frontend lint-tools ## Run linters, format checks and type checks

lint-backend:
	# mypy runs on app/ first so the full run reuses its cache (keeps memory use low).
	$(BACKEND) sh -c 'ruff check . && ruff format --check . && mypy app && mypy app tests migrations'

lint-frontend:
	$(FRONTEND) sh -c 'npm run lint && npm run format:check && npm run typecheck'

lint-tools:
	$(TOOLS) sh -c 'ruff check tools && ruff format --check tools && mypy --config-file backend/pyproject.toml tools'

format: ## Format all code
	$(BACKEND) sh -c 'ruff check --fix . && ruff format .'
	$(FRONTEND) npm run format
	$(TOOLS) sh -c 'ruff check --fix tools && ruff format tools'

gen-api: ## Regenerate frontend API types from the backend's OpenAPI schema
	# Build first: with --build, build progress would be written into the redirected output.
	$(DEV) build backend
	$(DEV) run --rm --no-deps -T backend python -m app.export_openapi > frontend/openapi.json
	$(FRONTEND) npm run gen:api

validate-content: ## Validate all content files
	$(TOOLS) python -m tools.content validate

engine-check: ## Check every line with Stockfish; writes content/reports/engine/
	$(TOOLS) python -m tools.content engine-check $(COURSE)

content-tool: ## Run another content command, e.g. make content-tool ARGS="wikibooks e4 e5"
	$(TOOLS) python -m tools.content $(ARGS)
