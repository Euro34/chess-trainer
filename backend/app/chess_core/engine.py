"""Access to a UCI chess engine. Knows nothing about FastAPI, the database or training modules."""

import logging
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from typing import Self

import chess
import chess.engine

logger = logging.getLogger(__name__)

# Mate scores are turned into large centipawn values so losses can be compared numerically.
MATE_SCORE_CP = 100_000


@dataclass(frozen=True)
class EngineInfo:
	"""What the engine reported about itself during the UCI handshake."""

	name: str


@dataclass(frozen=True)
class SearchSettings:
	"""Limits for one search. One thread, fixed nodes and a cleared hash make results repeatable."""

	nodes: int
	time_limit_seconds: float
	threads: int = 1
	hash_mb: int = 16


@dataclass(frozen=True)
class MoveAssessment:
	"""How a move compares with the engine's best move, from the mover's point of view."""

	best_move: chess.Move
	best_score_cp: int
	best_mate: int | None
	move_score_cp: int
	move_mate: int | None
	depth: int
	# False when the time limit stopped a search before its node count: not a normal result.
	complete: bool
	# The engine's best answer to `move` (the opponent's reply), if the search found one.
	reply: chess.Move | None = None

	@property
	def loss_cp(self) -> int:
		"""Centipawns lost compared with the best move (never negative)."""
		return max(0, self.best_score_cp - self.move_score_cp)


@dataclass(frozen=True)
class PositionEvaluation:
	"""The engine's view of a position, from White's point of view."""

	score_cp: int
	# Moves to mate: positive when White mates, negative when Black mates.
	mate: int | None
	depth: int
	best_move: chess.Move | None
	complete: bool


@dataclass(frozen=True)
class EngineLine:
	"""One principal variation with its score, from White's point of view."""

	score_cp: int
	# Moves to mate: positive when White mates, negative when Black mates.
	mate: int | None
	moves: tuple[chess.Move, ...]


@dataclass(frozen=True)
class TopLines:
	"""The engine's best lines in a position, best first."""

	lines: tuple[EngineLine, ...]
	depth: int
	complete: bool


def probe_engine(path: str, timeout_seconds: float) -> EngineInfo | None:
	"""Start the engine once to confirm it speaks UCI. Returns None when it is unavailable."""
	try:
		engine = chess.engine.SimpleEngine.popen_uci(path, timeout=timeout_seconds)
	except (OSError, chess.engine.EngineError, TimeoutError) as error:
		logger.warning("Engine at %s is unavailable: %s", path, error)
		return None
	try:
		return EngineInfo(name=engine.id.get("name", "unknown UCI engine"))
	finally:
		engine.quit()


class EngineSession:
	"""A running engine configured for repeatable move assessment."""

	def __init__(self, engine: chess.engine.SimpleEngine, settings: SearchSettings) -> None:
		self._engine = engine
		self._settings = settings
		self._limit = chess.engine.Limit(nodes=settings.nodes, time=settings.time_limit_seconds)
		engine.configure({"Threads": settings.threads, "Hash": settings.hash_mb})

	@classmethod
	def start(cls, path: str, settings: SearchSettings) -> Self:
		"""Start the engine process. Call close() when done."""
		return cls(chess.engine.SimpleEngine.popen_uci(path), settings)

	def close(self) -> None:
		"""Stop the engine process. Does nothing if it has already died."""
		# If the engine already died, quitting fails too; the original error matters more.
		with suppress(chess.engine.EngineError):
			self._engine.quit()

	@property
	def name(self) -> str:
		"""The engine's UCI name, e.g. 'Stockfish 17.1'."""
		return self._engine.id.get("name", "unknown UCI engine")

	@property
	def settings(self) -> SearchSettings:
		"""The limits every search uses."""
		return self._settings

	def assess_move(self, board: chess.Board, move: chess.Move) -> MoveAssessment:
		"""Compare `move` with the best move in `board`, each searched from a cleared hash."""
		best = self._search(board, root_moves=None)
		played = self._search(board, root_moves=[move])
		best_move = best.get("pv", [move])[0]
		reply_line = played.get("pv", [])
		best_score = best["score"].pov(board.turn)
		move_score = played["score"].pov(board.turn)
		return MoveAssessment(
			best_move=best_move,
			best_score_cp=best_score.score(mate_score=MATE_SCORE_CP),
			best_mate=best_score.mate(),
			move_score_cp=move_score.score(mate_score=MATE_SCORE_CP),
			move_mate=move_score.mate(),
			depth=min(best.get("depth", 0), played.get("depth", 0)),
			complete=self._is_complete(best) and self._is_complete(played),
			reply=reply_line[1] if len(reply_line) > 1 else self._best_reply(board, move),
		)

	def evaluate(self, board: chess.Board) -> PositionEvaluation:
		"""Evaluate a position that is not over (check `board.is_game_over()` first)."""
		info = self._search(board, root_moves=None)
		score = info["score"].white()
		line = info.get("pv", [])
		return PositionEvaluation(
			score_cp=score.score(mate_score=MATE_SCORE_CP),
			mate=score.mate(),
			depth=info.get("depth", 0),
			best_move=line[0] if line else None,
			complete=self._is_complete(info),
		)

	def top_lines(self, board: chess.Board, count: int) -> TopLines:
		"""The `count` best lines (MultiPV) in a position that is not over."""
		infos = self._engine.analyse(board, self._limit, multipv=count, game=object())
		lines = []
		for info in infos:
			if "score" not in info or not info.get("pv"):
				continue
			score = info["score"].white()
			lines.append(
				EngineLine(
					score_cp=score.score(mate_score=MATE_SCORE_CP),
					mate=score.mate(),
					moves=tuple(info["pv"]),
				)
			)
		return TopLines(
			lines=tuple(lines),
			depth=min((info.get("depth", 0) for info in infos), default=0),
			complete=bool(infos) and self._is_complete(infos[0]),
		)

	def _best_reply(self, board: chess.Board, move: chess.Move) -> chess.Move | None:
		"""The opponent's best answer to `move`, from a search of the position after it.

		Stockfish sometimes stops on the node limit with a principal variation that holds only
		the root move, so the reply has to be searched separately. Only a complete search counts.
		"""
		after = board.copy()
		after.push(move)
		if after.is_game_over():
			return None
		info = self._search(after, root_moves=None)
		line = info.get("pv", [])
		return line[0] if line and self._is_complete(info) else None

	def _search(
		self, board: chess.Board, root_moves: list[chess.Move] | None
	) -> chess.engine.InfoDict:
		# A new `game` object makes python-chess send `ucinewgame`, which clears the hash.
		return self._engine.analyse(board, self._limit, root_moves=root_moves, game=object())

	def _is_complete(self, info: chess.engine.InfoDict) -> bool:
		"""Reached the node count, or stopped early because it proved a mate.

		Stockfish ends a search before the node limit once a mate is proven (it reaches its
		maximum depth), so a mate score with fewer nodes is a normal result, not a cut-off one.
		"""
		if info.get("nodes", 0) >= self._settings.nodes:
			return True
		score = info.get("score")
		return score is not None and score.is_mate()


@contextmanager
def open_engine_session(path: str, settings: SearchSettings) -> Iterator[EngineSession]:
	"""Start the engine, yield a configured session, and always shut the engine down."""
	session = EngineSession.start(path, settings)
	try:
		yield session
	finally:
		session.close()
