"""Objects created once at startup and shared by request handlers."""

from dataclasses import dataclass
from typing import cast

from fastapi import Request
from sqlalchemy import Engine

from app.chess_core.analysis import EngineAnalyzer
from app.chess_core.engine import EngineInfo
from app.core.config import Settings
from app.modules.openings.content.catalog import CatalogLoad


@dataclass(frozen=True)
class Runtime:
	"""Process-wide resources, built in the app lifespan."""

	settings: Settings
	version: str
	db_engine: Engine
	engine_info: EngineInfo | None
	content: CatalogLoad
	# None when no engine was found at startup: judging then answers `unknown`.
	analyzer: EngineAnalyzer | None


def get_runtime(request: Request) -> Runtime:
	"""FastAPI dependency that returns the shared runtime."""
	return cast(Runtime, request.app.state.runtime)
