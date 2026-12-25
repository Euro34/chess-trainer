"""Objects created once at startup and shared by request handlers."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated, cast

from fastapi import Depends, Request
from fsrs import Scheduler
from sqlalchemy import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.chess_core.analysis import EngineAnalyzer
from app.chess_core.engine import EngineInfo
from app.core.clock import Clock, get_clock
from app.core.config import Settings
from app.core.items import ItemRegistry
from app.modules.game_analysis.state import MyGamesState
from app.modules.openings.content.catalog import CatalogLoad
from app.modules.progress.ratings import RatingRules, SqlRatingBook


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
	sessions: sessionmaker[Session]
	items: ItemRegistry
	scheduler: Scheduler
	my_games: MyGamesState


def get_runtime(request: Request) -> Runtime:
	"""FastAPI dependency that returns the shared runtime."""
	return cast(Runtime, request.app.state.runtime)


def get_session(runtime: Annotated[Runtime, Depends(get_runtime)]) -> Iterator[Session]:
	"""A database session for one request, closed afterwards."""
	with runtime.sessions() as session:
		yield session


def get_rating_book(
	runtime: Annotated[Runtime, Depends(get_runtime)],
	session: Annotated[Session, Depends(get_session)],
	clock: Annotated[Clock, Depends(get_clock)],
) -> SqlRatingBook:
	"""The ratings. Training modules use them as a `core.ratings.RatingBook`."""
	settings = runtime.settings
	rules = RatingRules(
		par=settings.rating_par,
		k_new=settings.rating_k_new,
		k=settings.rating_k,
		new_games=settings.rating_new_games,
	)
	return SqlRatingBook(session, clock, rules)
