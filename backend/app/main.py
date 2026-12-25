"""FastAPI application factory."""

import logging
import tomllib
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI

from app import analysis, health
from app.chess_core.analysis import EngineAnalyzer
from app.chess_core.engine import SearchSettings, probe_engine
from app.core.config import Settings, get_settings
from app.core.database import create_db_engine, create_session_factory, run_migrations
from app.core.errors import ErrorResponse, register_error_handlers
from app.core.items import ItemRegistry
from app.core.logging import configure_logging
from app.modules.game_analysis import router as my_games
from app.modules.game_analysis.state import create_my_games_state
from app.modules.openings import play_router as opening_player
from app.modules.openings import router as openings
from app.modules.openings.content.catalog import load_catalog
from app.modules.openings.progress_items import OpeningLineItems
from app.modules.progress import router as progress
from app.modules.progress.scheduling import create_scheduler
from app.modules.settings import router as user_settings
from app.runtime import Runtime

logger = logging.getLogger(__name__)

API_PREFIX = "/api"
# How long shutdown waits for a My Games job to reach a stopping point.
JOB_SHUTDOWN_WAIT_SECONDS = 10.0
PYPROJECT = Path(__file__).resolve().parents[1] / "pyproject.toml"
# Documenting these replaces FastAPI's default 422 schema, which our handlers never return.
SHARED_ERROR_RESPONSES: dict[int | str, dict[str, object]] = {
	422: {"model": ErrorResponse, "description": "The request is not valid."},
	500: {"model": ErrorResponse, "description": "Unexpected server error."},
}


def read_app_version() -> str:
	"""Read the version from pyproject.toml so it is defined in one place."""
	with PYPROJECT.open("rb") as file:
		return str(tomllib.load(file)["project"]["version"])


def create_app(settings: Settings | None = None) -> FastAPI:
	"""Build the app. Tests pass their own settings; production reads the environment."""
	resolved = settings or get_settings()
	version = read_app_version()

	@asynccontextmanager
	async def lifespan(app: FastAPI) -> AsyncIterator[None]:
		configure_logging(resolved.log_level)
		run_migrations(resolved.database_url)
		db_engine = create_db_engine(resolved.database_url)
		engine_info = probe_engine(resolved.engine_path, resolved.engine_probe_timeout_seconds)
		logger.info("Engine: %s", engine_info.name if engine_info else "unavailable")
		content = load_catalog(resolved.content_dir)
		for issue in content.issues:
			logger.warning("Content %s", issue)
		analyzer = _create_analyzer(resolved) if engine_info else None
		app.state.runtime = Runtime(
			settings=resolved,
			version=version,
			db_engine=db_engine,
			engine_info=engine_info,
			content=content,
			analyzer=analyzer,
			sessions=create_session_factory(db_engine),
			items=ItemRegistry([OpeningLineItems(content.catalog)]),
			scheduler=create_scheduler(resolved.review_desired_retention),
			my_games=create_my_games_state(resolved, engine_available=engine_info is not None),
		)
		yield
		# A running job finishes its current step and stops; daemon threads never block exit.
		app.state.runtime.my_games.jobs.cancel_current()
		app.state.runtime.my_games.jobs.wait(JOB_SHUTDOWN_WAIT_SECONDS)
		if analyzer is not None:
			analyzer.close()
		db_engine.dispose()

	app = FastAPI(
		title="Chess Trainer API",
		version=version,
		lifespan=lifespan,
		openapi_url=f"{API_PREFIX}/openapi.json",
		docs_url=f"{API_PREFIX}/docs",
		redoc_url=None,
		responses=SHARED_ERROR_RESPONSES,
	)
	register_error_handlers(app)
	app.include_router(health.router, prefix=API_PREFIX)
	app.include_router(openings.router, prefix=API_PREFIX)
	app.include_router(opening_player.router, prefix=API_PREFIX)
	app.include_router(opening_player.analysis_router, prefix=API_PREFIX)
	app.include_router(analysis.router, prefix=API_PREFIX)
	app.include_router(progress.router, prefix=API_PREFIX)
	app.include_router(user_settings.router, prefix=API_PREFIX)
	app.include_router(openings.sources_router, prefix=API_PREFIX)
	app.include_router(my_games.router, prefix=API_PREFIX)
	return app


def _create_analyzer(settings: Settings) -> EngineAnalyzer:
	"""The engine used for live judging; it starts its process on the first request."""
	search = SearchSettings(
		nodes=settings.judge_engine_nodes,
		time_limit_seconds=settings.judge_engine_time_limit_seconds,
		threads=settings.engine_threads,
		hash_mb=settings.engine_hash_mb,
	)
	return EngineAnalyzer(settings.engine_path, search, settings.judge_engine_cache_size)


app = create_app()
