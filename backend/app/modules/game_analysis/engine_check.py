"""Engine check of imported games: my evaluation after move 10 and my early mistakes.

It runs its own engine process (one thread, fixed nodes) in the job thread, so the trainer's
engine is never busy with it, and caches every evaluation by position in the database.
"""

from collections.abc import Callable, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from typing import Protocol

import chess

from app.chess_core.engine import MATE_SCORE_CP, PositionEvaluation, SearchSettings
from app.chess_core.engine import open_engine_session as _open_session
from app.chess_core.positions import position_key, side_to_move_at_ply

from .jobs import JobContext
from .models import GameMistake, ImportedGame, PositionEval
from .repository import GameRepository
from .summaries import AnalysisSummary

# Scores are capped before losses are computed, so walking into a forced mate counts as one
# large loss instead of a 100,000-centipawn one, and a won position cannot "lose" much more.
LOSS_CAP_CP = 1000


class PositionEvaluator(Protocol):
	"""Evaluates a position that is not over, or returns None if it cannot."""

	def evaluate(self, board: chess.Board) -> PositionEvaluation | None:
		"""White's point of view; None when the search did not finish normally."""
		...


type EvaluatorFactory = Callable[[], AbstractContextManager[PositionEvaluator]]


@dataclass(frozen=True)
class EngineCheckSettings:
	"""Search size and what counts as a mistake."""

	nodes: int
	eval_ply: int
	mistake_window_plies: int
	mistake_loss_cp: int


@dataclass(frozen=True)
class _Eval:
	"""An evaluation from White's side; game-over positions get an exact score and no move."""

	score_cp: int
	mate: int | None
	best_uci: str | None
	game_over: bool = False


class _SessionEvaluator:
	"""A PositionEvaluator over a running engine session; incomplete searches count as none."""

	def __init__(self, evaluate: Callable[[chess.Board], PositionEvaluation]) -> None:
		self._evaluate = evaluate

	def evaluate(self, board: chess.Board) -> PositionEvaluation | None:
		result = self._evaluate(board)
		return result if result.complete else None


def engine_evaluator_factory(path: str, search: SearchSettings) -> EvaluatorFactory:
	"""Start a dedicated engine process for one job and stop it afterwards."""

	@contextmanager
	def open_evaluator() -> Iterator[PositionEvaluator]:
		with _open_session(path, search) as session:
			yield _SessionEvaluator(session.evaluate)

	return open_evaluator


class _CachedEvaluator:
	"""Looks positions up in the database before asking the engine, and counts both."""

	def __init__(self, repository: GameRepository, engine: PositionEvaluator, nodes: int) -> None:
		self._repository = repository
		self._engine = engine
		self._nodes = nodes
		self.searched = 0
		self.cached = 0

	def evaluate(self, board: chess.Board) -> _Eval | None:
		outcome = board.outcome()
		if outcome is not None:
			# Decided positions need no search: a mate is the largest score, anything else 0.
			sign = 0 if outcome.winner is None else (1 if outcome.winner == chess.WHITE else -1)
			return _Eval(sign * MATE_SCORE_CP, None, None, game_over=True)
		key = position_key(board)
		stored = self._repository.position_eval(key, self._nodes)
		if stored is not None:
			self.cached += 1
			return _Eval(stored.score_cp, stored.mate, stored.best_uci)
		result = self._engine.evaluate(board)
		if result is None:
			return None
		self.searched += 1
		best = result.best_move.uci() if result.best_move else None
		self._repository.save_position_eval(
			PositionEval(
				position_key=key,
				nodes=self._nodes,
				score_cp=result.score_cp,
				mate=result.mate,
				best_uci=best,
			)
		)
		return _Eval(result.score_cp, result.mate, best)


def run_engine_check(
	repository: GameRepository,
	games: Sequence[ImportedGame],
	evaluator: PositionEvaluator,
	settings: EngineCheckSettings,
	context: JobContext,
) -> AnalysisSummary:
	"""Check every game not yet checked with these settings; commit after each game."""
	pending = [game for game in games if game.analysed_nodes != settings.nodes]
	cached = _CachedEvaluator(repository, evaluator, settings.nodes)
	analysed = incomplete = 0
	for index, game in enumerate(pending):
		if context.cancelled():
			break
		context.report(index, len(pending), f"Checking game {index + 1} of {len(pending)}")
		evaluation, mistakes, complete = _check_game(game, cached, settings)
		repository.save_analysis(game, settings.nodes, evaluation, mistakes)
		repository.commit()
		analysed += 1
		incomplete += 0 if complete else 1
	context.report(analysed, len(pending), "Finished")
	return AnalysisSummary(
		games=len(pending),
		analysed=analysed,
		positions_evaluated=cached.searched,
		positions_from_cache=cached.cached,
		incomplete=incomplete,
	)


def _check_game(
	game: ImportedGame, evaluator: _CachedEvaluator, settings: EngineCheckSettings
) -> tuple[tuple[int, int | None, int] | None, list[GameMistake], bool]:
	"""(my evaluation at the eval ply, my mistakes, whether every search finished)."""
	moves = [chess.Move.from_uci(uci) for uci in game.moves_uci.split()]
	my_color = chess.WHITE if game.my_color == "white" else chess.BLACK
	last = min(max(settings.eval_ply, settings.mistake_window_plies), len(moves))
	boards = [chess.Board()]
	for move in moves[:last]:
		board = boards[-1].copy(stack=False)
		board.push(move)
		boards.append(board)
	evals = [evaluator.evaluate(board) for board in boards]
	complete = all(evaluation is not None for evaluation in evals)

	eval_ply = min(settings.eval_ply, len(moves))
	at_ply = evals[eval_ply]
	evaluation = None
	if at_ply is not None and not at_ply.game_over:
		sign = 1 if my_color == chess.WHITE else -1
		mate = at_ply.mate * sign if at_ply.mate is not None else None
		evaluation = (at_ply.score_cp * sign, mate, eval_ply)

	mistakes: list[GameMistake] = []
	for ply in range(1, min(settings.mistake_window_plies, len(moves)) + 1):
		before, after = evals[ply - 1], evals[ply]
		if side_to_move_at_ply(ply) != my_color or before is None or after is None:
			continue
		# Separate searches of neighbouring positions disagree a little; the best move is
		# never a mistake, whatever the difference says.
		if moves[ply - 1].uci() == before.best_uci:
			continue
		loss = _capped(before, my_color) - _capped(after, my_color)
		if loss > settings.mistake_loss_cp:
			mistakes.append(_mistake(game, boards[ply - 1], moves[ply - 1], ply, before, loss))
	return evaluation, mistakes, complete


def _capped(evaluation: _Eval, color: chess.Color) -> int:
	score = evaluation.score_cp if color == chess.WHITE else -evaluation.score_cp
	return max(-LOSS_CAP_CP, min(LOSS_CAP_CP, score))


def _mistake(
	game: ImportedGame, board: chess.Board, move: chess.Move, ply: int, before: _Eval, loss: int
) -> GameMistake:
	best = chess.Move.from_uci(before.best_uci) if before.best_uci else None
	return GameMistake(
		game_id=game.id,
		ply=ply,
		position_key=position_key(board),
		fen_before=board.fen(),
		uci=move.uci(),
		san=board.san(move),
		best_uci=best.uci() if best else None,
		best_san=board.san(best) if best and best in board.legal_moves else None,
		loss_cp=loss,
	)
