"""A shared engine for live move assessment: one process, one search at a time, cached results."""

import logging
import threading
from collections import OrderedDict
from typing import Protocol

import chess
import chess.engine

from .engine import EngineSession, MoveAssessment, SearchSettings
from .positions import position_key

logger = logging.getLogger(__name__)


class MoveAssessor(Protocol):
	"""Anything that can assess a move; returns None when no trustworthy result is available."""

	# The engine's UCI name once known, e.g. "Stockfish 17.1".
	name: str | None

	def assess(self, board: chess.Board, move: chess.Move) -> MoveAssessment | None: ...


class EngineAnalyzer:
	"""Assesses moves with a long-running engine process.

	The engine is started on first use and restarted after a crash. Searches are serialised by a
	lock because one engine process can run only one search. Only complete results are cached
	(a search cut off by the time limit is not trustworthy) and only complete results are
	returned, so callers never present a cut-off search as an engine verdict.
	"""

	def __init__(self, path: str, settings: SearchSettings, cache_size: int) -> None:
		self._path = path
		self._settings = settings
		self._cache_size = cache_size
		self._cache: OrderedDict[tuple[str, str], MoveAssessment] = OrderedDict()
		self._session: EngineSession | None = None
		self._lock = threading.Lock()
		self.name: str | None = None

	def assess(self, board: chess.Board, move: chess.Move) -> MoveAssessment | None:
		"""Compare `move` with the engine's best move, or None if the engine cannot answer."""
		key = (position_key(board), move.uci())
		with self._lock:
			cached = self._cache.get(key)
			if cached is not None:
				self._cache.move_to_end(key)
				return cached
			result = self._search(board, move)
			if result is None or not result.complete:
				return None
			self._remember(key, result)
			return result

	def close(self) -> None:
		"""Stop the engine process."""
		with self._lock:
			self._stop()

	def _search(self, board: chess.Board, move: chess.Move) -> MoveAssessment | None:
		try:
			if self._session is None:
				self._session = EngineSession.start(self._path, self._settings)
				self.name = self._session.name
			return self._session.assess_move(board, move)
		except (chess.engine.EngineError, OSError, TimeoutError) as error:
			# Includes a crashed engine: drop the process so the next request starts a new one.
			logger.warning("Engine search failed: %s", error)
			self._stop()
			return None

	def _remember(self, key: tuple[str, str], result: MoveAssessment) -> None:
		self._cache[key] = result
		if len(self._cache) > self._cache_size:
			self._cache.popitem(last=False)

	def _stop(self) -> None:
		if self._session is not None:
			self._session.close()
			self._session = None
