"""My Games objects that live as long as the app: the job runner, HTTP and engine access."""

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime

from app.chess_core.engine import SearchSettings
from app.core.config import Settings
from app.modules.openings.game_lookup import GameDescription

from .engine_check import EvaluatorFactory, engine_evaluator_factory
from .http import HttpTransport, UrllibTransport
from .jobs import JobManager


class DescriptionCache:
	"""Game descriptions by (username, game URL). Content is fixed while the app runs."""

	def __init__(self) -> None:
		self._lock = threading.Lock()
		self._items: dict[tuple[str, str], GameDescription] = {}

	def get(self, username: str, url: str) -> GameDescription | None:
		"""A cached description."""
		with self._lock:
			return self._items.get((username, url))

	def put(self, username: str, url: str, description: GameDescription) -> None:
		"""Cache a description."""
		with self._lock:
			self._items[(username, url)] = description

	def forget(self, username: str) -> None:
		"""Drop a deleted player's descriptions."""
		with self._lock:
			self._items = {key: value for key, value in self._items.items() if key[0] != username}


@dataclass
class MyGamesState:
	"""Shared by every request. Tests replace `transport`, `sleep` and `evaluator_factory`."""

	transport: HttpTransport
	# None when no engine was found at startup: the engine check is then unavailable.
	evaluator_factory: EvaluatorFactory | None
	clock: Callable[[], datetime]
	sleep: Callable[[float], None] = time.sleep
	jobs: JobManager = field(init=False)
	descriptions: DescriptionCache = field(default_factory=DescriptionCache)

	def __post_init__(self) -> None:
		self.jobs = JobManager(self.clock)


def create_my_games_state(settings: Settings, engine_available: bool) -> MyGamesState:
	"""Real HTTP and, if an engine exists, a dedicated one-thread engine per check."""
	search = SearchSettings(
		nodes=settings.my_games_engine_nodes,
		time_limit_seconds=settings.my_games_engine_time_limit_seconds,
		threads=1,
		hash_mb=settings.engine_hash_mb,
	)
	return MyGamesState(
		transport=UrllibTransport(settings.my_games_request_timeout_seconds),
		evaluator_factory=(
			engine_evaluator_factory(settings.engine_path, search) if engine_available else None
		),
		clock=lambda: datetime.now(UTC),
	)
