"""The random opening player: a game against a bot that knows the user's repertoire.

A training game stops at mistakes: the user takes the move back or insists on it. A rated game
says nothing until it is over. In both, moves are judged in the same order: a listed mistake,
a course move, a move of the opening table, and only then the engine.

The parts: play_game.py (replaying a game, theory), play_bot.py (the bot's moves),
play_questions.py (the questions at the end), play_review.py (the check of every move).
"""

from collections.abc import Callable

import chess

from app.core.errors import AppError

from .content.catalog import Catalog
from .content.schema import LineQuiz
from .play_bot import OpponentBot
from .play_game import Game, PlayAnalyzer, PlayRules, create_context, engine_losses
from .play_questions import QuestionGrader
from .play_review import GameReviewer
from .play_schemas import (
	HintMove,
	PlayGradeRequest,
	PlayGradeResponse,
	PlayHint,
	PlayHintRequest,
	PlayMoveRequest,
	PlayMoveResponse,
	PlayPosition,
	PlayProgress,
	PlayResult,
	PlayReview,
)
from .verdicts import HTTP_CONFLICT, move_out, parse_uci_move

COUNTS_AS_MISTAKE: frozenset[PlayResult] = frozenset({"known_mistake", "engine_mistake"})
# How many moves an engine hint lists.
ENGINE_HINT_MOVES = 3


class OpeningPlayer:
	"""Plays, judges and reviews games over all courses of one side."""

	def __init__(
		self,
		catalog: Catalog,
		analyzer: PlayAnalyzer | None,
		engine_name: Callable[[], str | None],
		rules: PlayRules,
	) -> None:
		context = create_context(catalog, analyzer, engine_name, rules)
		self._analyzer = analyzer
		self._verdicts = context.verdicts
		self._theory = context.theory
		self._bot = OpponentBot(context)
		self._grader = QuestionGrader(context)
		self._reviewer = GameReviewer(context)

	def opponent_move(self, request: PlayPosition) -> PlayProgress:
		"""The bot's move, e.g. White's first move when the user plays Black."""
		game = self._theory.replay(request)
		if game.user_to_move:
			raise AppError(HTTP_CONFLICT, "wrong_turn", "It is not the opponent's turn.")
		return self._bot.advance(game)

	def judge(self, request: PlayMoveRequest) -> PlayMoveResponse:
		"""Judge the user's move and, if it is accepted, play the bot's reply."""
		game = self._users_turn(request)
		move = parse_uci_move(game.board, request.move, len(request.moves) + 1)
		after = self._theory.step(game, move)
		if game.mode == "rated":
			return self._answer(game, move, "accepted", progress=self._bot.advance(after))
		return self._judge_training(game, move, after, keep=request.keep)

	def hint(self, request: PlayHintRequest) -> PlayHint:
		"""Moves to play here, from the user's courses or from the engine."""
		game = self._users_turn(request)
		if game.mode == "rated":
			raise AppError(HTTP_CONFLICT, "no_hints", "A rated game has no hints.")
		moves = self._course_hint(game) if request.source == "course" else self._engine_hint(game)
		return PlayHint(source=request.source, in_repertoire=game.left_ply is None, moves=moves)

	def grade(self, request: PlayGradeRequest) -> PlayGradeResponse:
		"""Grade the answers about the final position."""
		game = self._theory.replay(request)
		return self._grader.grade(game, self._finished_quiz(game), request)

	def review(self, request: PlayPosition) -> PlayReview:
		"""Check every move of a finished game."""
		game = self._theory.replay(request)
		self._finished_quiz(game)
		return self._reviewer.review(game)

	# --- judging ---------------------------------------------------------------------------

	def _judge_training(
		self, game: Game, move: chess.Move, after: Game, *, keep: bool
	) -> PlayMoveResponse:
		"""Theory first; the engine judges only what theory does not know."""
		theory = self._theory
		listed = theory.listed_mistake(game.side, game.board, move)
		if listed is None and after.left_ply is None:
			return self._answer(game, move, "book", progress=self._bot.advance(after))
		known = listed is None and theory.theory_move(game.side, game.board, move) is not None
		# A listed mistake explains itself; the engine is asked only once the move stays.
		ask_engine = not known and (listed is None or keep)
		verdict = self._verdicts.engine(game.board, move) if ask_engine else None
		result: PlayResult
		if listed is not None:
			result = "known_mistake"
		elif known:
			result = "theory"
		elif verdict is None:
			result = "unknown"
		else:
			result = "engine_mistake" if verdict.view.costly else "playable"
		accepted = keep or self._is_accepted(game, result)
		expected = theory.book_moves(game) if game.left_ply is None else []
		if not expected and not accepted and verdict is not None:
			expected = [verdict.view.best_move]
		return self._answer(
			game,
			move,
			result,
			kept=keep,
			expected_moves=expected,
			other_opening=theory.opening_at(after),
			mistake=self._verdicts.mistake(game.board, move, listed) if listed else None,
			engine=verdict.view if verdict else None,
			progress=self._bot.advance(after) if accepted else None,
		)

	@staticmethod
	def _is_accepted(game: Game, result: PlayResult) -> bool:
		"""Whether the game goes on. Outside the courses nobody else could judge the move."""
		return result in {"theory", "playable"} or (
			result == "unknown" and game.left_ply is not None
		)

	def _answer(
		self,
		game: Game,
		move: chess.Move,
		result: PlayResult,
		*,
		kept: bool = False,
		**fields: object,
	) -> PlayMoveResponse:
		values: dict[str, object] = {
			"result": result,
			"counts_as_mistake": result in COUNTS_AS_MISTAKE and not kept,
			"in_repertoire": game.left_ply is None,
			"move": move_out(game.board, move),
			"expected_moves": [],
			"other_opening": None,
			"mistake": None,
			"engine": None,
			"progress": None,
		}
		values.update(fields)
		return PlayMoveResponse.model_validate(values)

	# --- hints -----------------------------------------------------------------------------

	def _course_hint(self, game: Game) -> list[HintMove]:
		"""The repertoire's moves here, each with the courses that play it."""
		if game.left_ply is not None:
			return []
		return [
			HintMove(
				move=move,
				loss_cp=None,
				courses=self._theory.courses_playing(game.side, game.key, move.uci),
			)
			for move in self._theory.book_moves(game)
		]

	def _engine_hint(self, game: Game) -> list[HintMove]:
		"""The engine's best moves, best first."""
		losses = engine_losses(self._analyzer, game.board, ENGINE_HINT_MOVES)
		return [
			HintMove(move=move_out(game.board, move), loss_cp=loss, courses=[])
			for move, loss in losses.items()
		]

	# --- the state of the game -------------------------------------------------------------

	def _users_turn(self, request: PlayPosition) -> Game:
		game = self._theory.replay(request)
		if not game.user_to_move:
			raise AppError(HTTP_CONFLICT, "wrong_turn", "It is not your turn.")
		if game.board.is_game_over():
			raise AppError(HTTP_CONFLICT, "line_finished", "This game is finished.")
		return game

	def _finished_quiz(self, game: Game) -> LineQuiz | None:
		"""The questions written for the line of a finished game; 409 if it is not finished.

		Outside the courses any position after the user's move may be the last one: the bot
		stops there when the engine fails.
		"""
		if game.board.is_game_over():
			return None
		ended = None if game.user_to_move else self._bot.finished_line(game)
		if ended is None and (game.user_to_move or game.left_ply is None):
			raise AppError(HTTP_CONFLICT, "game_not_finished", "This game is not finished.")
		return ended[1].file.quiz if ended else None
