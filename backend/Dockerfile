# syntax=docker/dockerfile:1

FROM python:3.15-slim-trixie AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
	PYTHONUNBUFFERED=1 \
	UV_PROJECT_ENVIRONMENT=/opt/venv \
	UV_LINK_MODE=copy \
	UV_COMPILE_BYTECODE=1 \
	PATH=/opt/venv/bin:$PATH \
	ENGINE_PATH=/usr/games/stockfish \
	CONTENT_DIR=/content \
	DATABASE_URL=sqlite:////data/chess-trainer.db
# Debian's stockfish package runs natively on arm64; no source build needed.
RUN apt-get update \
	&& apt-get install -y --no-install-recommends stockfish \
	&& rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /usr/local/bin/uv
# /data is created here so the named volume inherits the non-root owner on first use.
RUN useradd --create-home --uid 1000 app \
	&& mkdir -p /data /content \
	&& chown app:app /data
WORKDIR /app
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
	CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4)"]

FROM base AS dev
COPY pyproject.toml uv.lock ./
RUN uv sync --locked
COPY . .
USER app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

FROM base AS prod
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY alembic.ini ./
COPY migrations ./migrations
COPY app ./app
USER app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
