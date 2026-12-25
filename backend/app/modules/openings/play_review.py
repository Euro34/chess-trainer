"""The review after a random opening game: every move against theory and the engine."""

import chess

from app.chess_core.winning_chances import winning_chances

from .content.traps import Trap
from .play_game import Game, PlayContext
from .play_schemas import (
	PlayReview,
	ReviewedMove,
	ReviewVerdict,
	SurpriseOut,
	TrapOut,
)
from .schemas import EngineOut, Side
from .verdicts import SIDE_COLORS, move_out, side_to_move

# How many theory moves are listed for a position; the start position alone has twenty.
MAX_THEORY_MOVES = 6


class GameReviewer:
	"""Checks the moves of a finished game."""

	def __init__(self, context: PlayContext) -> None:
		self._rules = context.rules
		self._present = context.present
		self._verdicts = context.verdicts
		self._theory = context.theory

	def review(self, game: Game) -> PlayReview:
		"""Every move of the game, the bot's surprise, and what the game is worth."""
		board = chess.Board()
		moves: list[ReviewedMove] = []
		for move in game.board.move_stack:
			by_user = board.turn == SIDE_COLORS[game.side]
			moves.append(
				self.check_move(game.side, board, move)
				if by_user
				else self._bot_move(game, board, move)
			)
			board.push(move)
		return PlayReview(
			moves=moves,
			surprise=self._surprise(game),
			mistakes=sum(move.verdict == "mistake" for move in moves),
			score=self._score(moves),
		)

	def check_move(
		self, courses_of: Side | None, board: chess.Board, move: chess.Move
	) -> ReviewedMove:
		"""The verdict on a move: theory first, from the courses of one side or both (None)."""
		listed = self._theory.listed_mistake(side_to_move(board), board, move)
		theory = self._theory.theory_move(courses_of, board, move) if listed is None else None
		verdict = self._verdicts.engine(board, move)
		engine = verdict.view if verdict else None
		result: ReviewVerdict
		if listed is not None:
			result = "mistake"
		elif theory is not None:
			result = "theory"
		else:
			result = self._by_cost(engine)
		return ReviewedMove(
			ply=board.ply() + 1,
			move=move_out(board, move),
			by_user=True,
			verdict=result,
			theory=theory,
			theory_moves=self._theory.sound_moves(courses_of, board)[:MAX_THEORY_MOVES],
			mistake=self._verdicts.mistake(board, move, listed) if listed else None,
			engine=engine,
		)

	def _bot_move(self, game: Game, board: chess.Board, move: chess.Move) -> ReviewedMove:
		return ReviewedMove(
			ply=board.ply() + 1,
			move=move_out(board, move),
			by_user=False,
			verdict=None,
			theory=self._theory.theory_move(game.side, board, move),
			theory_moves=[],
			mistake=None,
			engine=None,
		)

	def _by_cost(self, engine: EngineOut | None) -> ReviewVerdict:
		if engine is None:
			return "unknown"
		if engine.costly:
			return "mistake"
		return "inaccuracy" if engine.loss_cp > self._rules.inaccuracy_loss_cp else "good"

	def _score(self, moves: list[ReviewedMove]) -> float | None:
		"""1 minus the winning chances lost, on the scale of the rules. Theory costs nothing."""
		lost = 0.0
		for move in moves:
			if not move.by_user or move.verdict == "theory":
				continue
			if move.engine is None:
				return None
			best = winning_chances(move.engine.best_score_cp)
			lost += max(0.0, best - winning_chances(move.engine.move_score_cp))
		return max(0.0, 1 - lost / self._rules.zero_score_loss)

	# --- the surprise ----------------------------------------------------------------------

	def _surprise(self, game: Game) -> SurpriseOut | None:
		ply = game.trap_ply if game.trap else game.blunder_ply
		if ply is None:
			return None
		board = chess.Board()
		for move in game.board.move_stack[: ply - 1]:
			board.push(move)
		move = game.board.move_stack[ply - 1]
		verdict = self._verdicts.engine(board, move)
		loss = verdict.view.loss_cp if verdict else None
		if game.trap is None and loss is not None and loss <= self._rules.playable_loss_cp:
			# The engine's own move, played because every other reply was blocked.
			return None
		return SurpriseOut(
			kind="trap" if game.trap else "blunder",
			ply=ply,
			move=move_out(board, move),
			loss_cp=loss,
			trap=self._trap(game, game.trap, ply) if game.trap else None,
		)

	def _trap(self, game: Game, trap: Trap, ply: int) -> TrapOut:
		board = chess.Board()
		for move in game.board.move_stack[:ply]:
			board.push(move)
		replies = game.board.move_stack[ply : ply + 1]
		fell = any(
			board.san(reply) == mistake.move for reply in replies for mistake in trap.file.mistakes
		)
		return TrapOut(**self._present.trap(trap, board).model_dump(), fell_for_it=fell)
