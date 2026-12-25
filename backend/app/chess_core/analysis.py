"""A shared engine for live move assessment: one process, one search at a time, cached results."""

import logging
import threading
from collections import OrderedDict
from collections.abc import Callable
from typing import Protocol

import chess
import chess.engine

from .engine import EngineSession, MoveAssessment, PositionEvaluation, SearchSettings, TopLines
from .positions import position_key

logger = logging.getLogger(__name__)


class MoveAssessor(Protocol):
	"""Anything that can assess a move; returns None when no trustworthy result is available."""

	# The engine's UCI name once known, e.g. "Stockfish 17.1".
	name: str | None

	def assess(self, board: chess.Board, move: chess.Move) -> MoveAssessment | None: ...


class _LruCache[K, V]:
	"""A small least-recently-used cache."""

	def __init__(self, size: int) -> None:
		self._size = size
		self._items: OrderedDict[K, V] = OrderedDict()

	def get(self, key: K) -> V | None:
		value = self._items.get(key)
		if value is not None:
			self._items.move_to_end(key)
		return value

	def put(self, key: K, value: V) -> None:
		self._items[key] = value
		if len(self._items) > self._size:
			self._items.popitem(last=False)


class EngineAnalyzer:
	"""Assesses moves and evaluates positions with a long-running engine process.

	The engine is started on first use and restarted after a crash. Searches are serialised by a
	lock because one engine process can run only one search. Only complete results are cached
	(a search cut off by the time limit is not trustworthy) and only complete results are
	returned, so callers never present a cut-off search as an engine verdict.
	"""

	def __init__(self, path: str, settings: SearchSettings, cache_size: int) -> None:
		self._path = path
		self._settings = settings
		self._assessments: _LruCache[tuple[str, str], MoveAssessment] = _LruCache(cache_size)
		self._evaluations: _LruCache[str, PositionEvaluation] = _LruCache(cache_size)
		self._top_lines: _LruCache[tuple[str, int], TopLines] = _LruCache(cache_size)
		self._session: EngineSession | None = None
		self._lock = threading.Lock()
		self.name: str | None = None

	def assess(self, board: chess.Board, move: chess.Move) -> MoveAssessment | None:
		"""Compare `move` with the engine's best move, or None if the engine cannot answer."""
		key = (position_key(board), move.uci())
		with self._lock:
			cached = self._assessments.get(key)
			if cached is not None:
				return cached
			result = self._run(lambda session: session.assess_move(board, move))
			if result is None or not result.complete:
				return None
			self._assessments.put(key, result)
			return result

	def evaluate(self, board: chess.Board) -> PositionEvaluation | None:
		"""The engine's evaluation of a position that is not over, or None."""
		key = position_key(board)
		with self._lock:
			cached = self._evaluations.get(key)
			if cached is not None:
				return cached
			result = self._run(lambda session: session.evaluate(board))
			if result is None or not result.complete:
				return None
			self._evaluations.put(key, result)
			return result

	def top_lines(self, board: chess.Board, count: int) -> TopLines | None:
		"""The engine's `count` best lines in a position that is not over, or None."""
		key = (position_key(board), count)
		with self._lock:
			cached = self._top_lines.get(key)
			if cached is not None:
				return cached
			result = self._run(lambda session: session.top_lines(board, count))
			if result is None or not result.complete or not result.lines:
				return None
			self._top_lines.put(key, result)
			return result

	def close(self) -> None:
		"""Stop the engine process."""
		with self._lock:
			self._stop()

	def _run[T](self, search: Callable[[EngineSession], T]) -> T | None:
		try:
			if self._session is None:
				self._session = EngineSession.start(self._path, self._settings)
				self.name = self._session.name
			return search(self._session)
		except (chess.engine.EngineError, OSError, TimeoutError) as error:
			# Includes a crashed engine: drop the process so the next request starts a new one.
			logger.warning("Engine search failed: %s", error)
			self._stop()
			return None

	def _stop(self) -> None:
		if self._session is not None:
			self._session.close()
			self._session = None
