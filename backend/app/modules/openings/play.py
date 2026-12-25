"""The random opening player: a game against a bot that knows the user's repertoire.

The bot replies with a random line of any course for the user's side. In some games it leaves
the repertoire once with an engine-chosen move, and the user has to find sound answers alone.
The user may leave the repertoire too: a move that costs little is simply played, a mistake only
if the user insists. The bot then follows the opening table (see `_reply_off_book`).

The API is stateless. Every random choice comes from the game's seed and the ply, and whether
anyone has left the repertoire is worked out by replaying the moves.
"""

import random
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Protocol, get_args

import chess

from app.chess_core.analysis import MoveAssessor
from app.chess_core.engine import EngineLine, PositionEvaluation, TopLines
from app.chess_core.positions import position_key
from app.core.errors import AppError

from .content.catalog import Catalog
from .content.graph import GraphNode
from .content.schema import KeyFactor, LineQuiz
from .content.validator import Course, Line
from .play_schemas import (
	CourseRef,
	EvaluationBand,
	EvaluationGrade,
	FactorGrade,
	HintMove,
	PlanGrade,
	PlayedLine,
	PlayGradeRequest,
	PlayGradeResponse,
	PlayHint,
	PlayHintRequest,
	PlayMoveRequest,
	PlayMoveResponse,
	PlayPosition,
	PlayProgress,
	PlayQuiz,
	PlayResult,
	SurpriseFrequency,
	SurpriseOut,
)
from .presenters import ContentPresenter
from .schemas import MoveOut, OpeningRef, Side
from .verdicts import (
	HTTP_CONFLICT,
	SIDE_COLORS,
	VerdictBuilder,
	find_known_mistake,
	line_preference,
	move_out,
	parse_uci_move,
)

COUNTS_AS_MISTAKE: frozenset[PlayResult] = frozenset({"known_mistake", "engine_mistake"})
# Moves that leave the repertoire but cost little: the game goes on without a stop.
SOUND_DEPARTURES: frozenset[PlayResult] = frozenset({"other_opening", "playable"})
# The share of games with a surprise (at most one per game).
SURPRISE_RATES: dict[SurpriseFrequency, float] = {
	"never": 0.0,
	"sometimes": 0.25,
	"often": 0.5,
	"always": 1.0,
}
# The bot's first move is always from the repertoire, so there is an opening to recognise.
FIRST_SURPRISE_TURN = 2
# How many moves an engine hint lists.
ENGINE_HINT_MOVES = 3


class PlayAnalyzer(MoveAssessor, Protocol):
	"""The engine as the player needs it: judging moves, evaluating and listing moves."""

	def evaluate(self, board: chess.Board) -> PositionEvaluation | None: ...

	def top_lines(self, board: chess.Board, count: int) -> TopLines | None: ...


@dataclass(frozen=True)
class PlayRules:
	"""The limits of a game (configuration `PLAY_*` and `JUDGE_PLAYABLE_LOSS_CP`)."""

	playable_loss_cp: int
	surprise_latest_turn: int
	surprise_max_loss_cp: int
	surprise_candidates: int
	followup_moves: int
	equal_cp: int
	clear_cp: int
	band_tolerance_cp: int


@dataclass(frozen=True)
class Game:
	"""A replayed game."""

	side: Side
	seed: int
	surprise: SurpriseFrequency
	board: chess.Board
	# The move that left the repertoire (None while in it) and who played it.
	left_ply: int | None = None
	# The position before the bot's surprise. After one, the game never returns to the book.
	board_before_surprise: chess.Board | None = None

	@property
	def user_to_move(self) -> bool:
		"""Whether it is the user's turn."""
		return self.board.turn == SIDE_COLORS[self.side]

	@property
	def followups(self) -> int:
		"""How many moves the user has played since the repertoire was left."""
		if self.left_ply is None:
			return 0
		plies = self.board.ply() - self.left_ply
		return (plies + 1) // 2 if self.board_before_surprise else plies // 2

	def rng(self, purpose: str) -> random.Random:
		"""Random choices for one purpose at this point of the game, the same every time."""
		return random.Random(f"{self.seed}:{self.board.ply()}:{purpose}")


def evaluation_band(score_cp: int, rules: PlayRules) -> EvaluationBand:
	"""The answer that fits a score from the user's side."""
	if abs(score_cp) <= rules.equal_cp:
		return "equal"
	if score_cp > 0:
		return "clearly_better" if score_cp > rules.clear_cp else "slightly_better"
	return "clearly_worse" if score_cp < -rules.clear_cp else "slightly_worse"


def accepted_bands(score_cp: int, rules: PlayRules) -> set[EvaluationBand]:
	"""Every answer that counts as right: near a limit, the bands on both sides of it."""
	tolerance = rules.band_tolerance_cp
	return {evaluation_band(score_cp + shift, rules) for shift in (-tolerance, 0, tolerance)}


class OpeningPlayer:
	"""Plays and judges games over all courses of one side."""

	def __init__(
		self,
		catalog: Catalog,
		analyzer: PlayAnalyzer | None,
		engine_name: Callable[[], str | None],
		rules: PlayRules,
	) -> None:
		self._catalog = catalog
		self._analyzer = analyzer
		self._rules = rules
		self._present = ContentPresenter(catalog)
		self._verdicts = VerdictBuilder(
			catalog, self._present, analyzer, engine_name, rules.playable_loss_cp
		)

	# --- public ----------------------------------------------------------------------------

	def opponent_move(self, request: PlayPosition) -> PlayProgress:
		"""The bot's move, e.g. White's first move when the user plays Black."""
		game = self._replay(request)
		if game.user_to_move:
			raise AppError(HTTP_CONFLICT, "wrong_turn", "It is not the opponent's turn.")
		return self._advance(game)

	def judge(self, request: PlayMoveRequest) -> PlayMoveResponse:
		"""Judge the user's move and, if it is accepted, play the bot's reply."""
		game = self._replay(request)
		if not game.user_to_move:
			raise AppError(HTTP_CONFLICT, "wrong_turn", "It is not your turn.")
		move = parse_uci_move(game.board, request.move, len(request.moves) + 1)
		after = self._step(game, move)
		if after.left_ply is None:
			return self._answer(game, move, "book", progress=self._advance(after))
		if game.left_ply is None:
			return self._judge_leaving(game, move, after, keep=request.keep)
		return self._judge_off_book(game, move, after, keep=request.keep)

	def hint(self, request: PlayHintRequest) -> PlayHint:
		"""Moves to play here, from the user's courses or from the engine."""
		game = self._replay(request)
		if not game.user_to_move:
			raise AppError(HTTP_CONFLICT, "wrong_turn", "It is not your turn.")
		moves = self._course_hint(game) if request.source == "course" else self._engine_hint(game)
		return PlayHint(source=request.source, in_repertoire=game.left_ply is None, moves=moves)

	def grade(self, request: PlayGradeRequest) -> PlayGradeResponse:
		"""Grade the answers about the final position."""
		game = self._replay(request)
		if game.user_to_move and not game.board.is_game_over():
			raise AppError(HTTP_CONFLICT, "game_not_finished", "This game is not finished.")
		quiz = None
		if game.left_ply is None:
			line = self._bot_line(game)[1]
			if not _ends_at(line, position_key(game.board)):
				raise AppError(HTTP_CONFLICT, "game_not_finished", "This game is not finished.")
			quiz = line.file.quiz
		return PlayGradeResponse(
			evaluation=self._grade_evaluation(game, request.evaluation),
			factor=self._grade_factor(quiz, request.factor),
			plan=self._grade_plan(game, quiz, request.plan),
		)

	# --- the repertoire --------------------------------------------------------------------

	def _book(self, side: Side, key: str) -> list[tuple[Course, GraphNode]]:
		"""The courses for this side that reach a position, in a stable order."""
		found = []
		for course_id in sorted(self._catalog.courses):
			course = self._catalog.courses[course_id]
			node = course.graph.node(key) if course.file.side == side else None
			if node is not None:
				found.append((course, node))
		return found

	def _replay(self, request: PlayPosition) -> Game:
		"""Replay the moves and work out who left the repertoire, and when."""
		game = Game(request.side, request.seed, request.surprise, chess.Board())
		for index, uci in enumerate(request.moves):
			game = self._step(game, parse_uci_move(game.board, uci, index + 1))
		return game

	def _step(self, game: Game, move: chess.Move) -> Game:
		"""The game after one more move.

		If the user left the repertoire, a transposition leads back into it. A surprise is for
		good, so that the promised number of answers follows.
		"""
		board = game.board.copy()
		board.push(move)
		moved = replace(game, board=board)
		if game.board_before_surprise is not None:
			return moved
		if self._book(game.side, position_key(board)):
			return replace(moved, left_ply=None)
		if game.left_ply is not None:
			return moved
		surprised = None if game.user_to_move else game.board
		return replace(moved, left_ply=board.ply(), board_before_surprise=surprised)

	def _bot_line(self, game: Game) -> tuple[Course, Line, int]:
		"""The line the bot follows from here, and how many of its moves have been played.

		The course is chosen first, then one of its lines, so that large courses do not come
		up more often than small ones. A line that ends here can be chosen too.
		"""
		options = self._book(game.side, position_key(game.board))
		if not options:
			raise AppError(HTTP_CONFLICT, "position_not_in_repertoire", "No course line is here.")
		rng = game.rng("line")
		course, node = rng.choice(options)
		unique = {occurrence.line_id: occurrence for occurrence in node.occurrences}
		ordered = sorted(unique.values(), key=lambda item: line_preference(course, item.line_id))
		chosen = rng.choice(ordered)
		return course, course.lines[chosen.line_id], chosen.next_ply - 1

	def _book_moves(self, game: Game) -> list[MoveOut]:
		"""Every repertoire move for the user here."""
		moves = {
			edge.uci: MoveOut(uci=edge.uci, san=edge.san)
			for _, node in self._book(game.side, position_key(game.board))
			for edge in node.edges.values()
		}
		return list(moves.values())

	# --- judging ---------------------------------------------------------------------------

	def _judge_leaving(
		self, game: Game, move: chess.Move, after: Game, *, keep: bool
	) -> PlayMoveResponse:
		"""A move outside the repertoire: played if it costs little or the user insists."""
		expected = self._book_moves(game)
		if not expected:
			raise AppError(HTTP_CONFLICT, "line_finished", "The repertoire ends here.")
		mistake = next(
			(
				found
				for course, _ in self._book(game.side, position_key(game.board))
				if (found := find_known_mistake(course, game.board, move)) is not None
			),
			None,
		)
		opening = self._opening(after)
		# A listed mistake explains itself; the engine is asked only once the move stays.
		verdict = None if mistake and not keep else self._verdicts.engine(game.board, move)
		result: PlayResult
		if mistake is not None:
			result = "known_mistake"
		elif verdict is None:
			result = "unknown"
		elif verdict.view.costly:
			# A name does not make a move good.
			result = "engine_mistake"
		else:
			result = "other_opening" if opening is not None else "playable"
		accepted = keep or result in SOUND_DEPARTURES
		return self._answer(
			game,
			move,
			result,
			kept=keep,
			expected_moves=expected,
			other_opening=opening,
			mistake=self._verdicts.mistake(game.board, move, mistake) if mistake else None,
			engine=verdict.view if verdict else None,
			progress=self._advance(after) if accepted else None,
		)

	def _judge_off_book(
		self, game: Game, move: chess.Move, after: Game, *, keep: bool
	) -> PlayMoveResponse:
		"""Outside the repertoire any sound move is accepted; others only if the user insists."""
		if game.board.is_game_over() or (
			game.board_before_surprise and game.followups >= self._rules.followup_moves
		):
			raise AppError(HTTP_CONFLICT, "line_finished", "This game is finished.")
		verdict = self._verdicts.engine(game.board, move)
		result: PlayResult = "unknown"
		if verdict is not None:
			result = "engine_mistake" if verdict.view.costly else "good_reply"
		accepted = keep or result != "engine_mistake"
		return self._answer(
			game,
			move,
			result,
			kept=keep,
			expected_moves=[] if accepted or verdict is None else [verdict.view.best_move],
			other_opening=self._opening(after),
			engine=verdict.view if verdict else None,
			progress=self._advance(after) if accepted else None,
		)

	def _opening(self, game: Game) -> OpeningRef | None:
		"""The name of the position on the board, with a course about it if there is one."""
		return self._verdicts.named_opening(position_key(game.board), game.side)

	# --- hints -----------------------------------------------------------------------------

	def _course_hint(self, game: Game) -> list[HintMove]:
		"""The repertoire's moves here, each with the courses that play it."""
		if game.left_ply is not None:
			return []
		book = self._book(game.side, position_key(game.board))
		return [
			HintMove(
				move=move,
				loss_cp=None,
				courses=[
					CourseRef(id=course.file.id, name=course.file.name)
					for course, node in book
					if move.uci in node.edges
				],
			)
			for move in self._book_moves(game)
		]

	def _engine_hint(self, game: Game) -> list[HintMove]:
		"""The engine's best moves, best first."""
		losses = self._engine_losses(game.board, ENGINE_HINT_MOVES)
		return [
			HintMove(move=move_out(game.board, move), loss_cp=loss, courses=[])
			for move, loss in sorted(losses.items(), key=lambda item: item[1])
		]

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
			"surprise": self._surprise_out(game),
			"progress": None,
		}
		values.update(fields)
		return PlayMoveResponse.model_validate(values)

	# --- the bot ---------------------------------------------------------------------------

	def _advance(self, game: Game) -> PlayProgress:
		"""The bot's turn: finish the game, follow a line, or leave the repertoire."""
		if game.left_ply is not None:
			return self._reply_off_book(game)
		course, line, line_ply = self._bot_line(game)
		if line_ply >= len(line.played):
			return self._progress(
				game,
				None,
				line=PlayedLine(
					course_id=course.file.id,
					course_name=course.file.name,
					line_id=line.file.id,
					line_name=line.file.name,
				),
				quiz=_quiz_choices(game, line.file.quiz),
			)
		# Its last chance in this line, if no move of the bot follows the next one.
		last_turn = line_ply + 2 >= len(line.played)
		move = self._surprise_move(game, last_turn=last_turn) or line.played[line_ply].move
		return self._progress(game, move)

	def _progress(
		self,
		game: Game,
		reply: chess.Move | None,
		*,
		line: PlayedLine | None = None,
		quiz: PlayQuiz | None = None,
	) -> PlayProgress:
		"""The bot's reply; without one the game is over."""
		after = self._step(game, reply) if reply else game
		return PlayProgress(
			opponent_reply=move_out(game.board, reply) if reply else None,
			finished=reply is None or after.board.is_game_over(),
			opening=self._opening_so_far(after),
			line=line,
			quiz=quiz,
		)

	def _opening_so_far(self, game: Game) -> OpeningRef | None:
		"""The last named position of the game."""
		names = self._catalog.opening_names
		board = chess.Board()
		latest = None
		for move in game.board.move_stack:
			board.push(move)
			key = position_key(board)
			if names.named_at(key):
				latest = key
		return self._verdicts.named_opening(latest, game.side) if latest else None

	def _reply_off_book(self, game: Game) -> PlayProgress:
		"""Follow the opening the user chose, or answer with the engine's best move.

		After a surprise the game ends once the user has played enough moves. An opening the
		user chose goes on for as long as the opening table knows it.
		"""
		known = [] if game.board_before_surprise else self._table_moves(game)
		enough = game.followups >= self._rules.followup_moves and not known
		reply = None
		if not enough and not game.board.is_game_over():
			reply = self._table_reply(game, known) or self._engine_reply(game)
		return self._progress(game, reply)

	def _table_moves(self, game: Game) -> list[chess.Move]:
		"""The moves of listed openings from here; one entry per opening that plays it."""
		next_moves = self._catalog.opening_names.next_moves(position_key(game.board))
		return [chess.Move.from_uci(uci) for uci in next_moves]

	def _table_reply(self, game: Game, known: list[chess.Move]) -> chess.Move | None:
		"""A random listed move the engine finds sound (any listed move without the engine)."""
		if not known:
			return None
		losses = self._engine_losses(game.board, self._rules.surprise_candidates)
		sound = [
			move
			for move in known
			if not losses or (move in losses and losses[move] <= self._rules.playable_loss_cp)
		]
		return game.rng("table").choice(sound) if sound else None

	def _engine_reply(self, game: Game) -> chess.Move | None:
		evaluation = self._analyzer.evaluate(game.board) if self._analyzer else None
		return evaluation.best_move if evaluation else None

	def _surprise_move(self, game: Game, *, last_turn: bool) -> chess.Move | None:
		"""A move outside the repertoire, if this game has a surprise and it is due now."""
		plan = random.Random(f"{game.seed}:surprise")
		if plan.random() >= SURPRISE_RATES[game.surprise]:
			return None
		planned_turn = plan.randint(FIRST_SURPRISE_TURN, self._rules.surprise_latest_turn)
		turn = game.board.fullmove_number
		if turn < FIRST_SURPRISE_TURN or (turn < planned_turn and not last_turn):
			return None
		sound: list[chess.Move] = []
		punishable: list[chess.Move] = []
		for move, loss in self._engine_losses(game.board, self._rules.surprise_candidates).items():
			if loss > self._rules.surprise_max_loss_cp:
				continue
			if self._book(game.side, position_key(self._step(game, move).board)):
				continue
			(sound if loss <= self._rules.playable_loss_cp else punishable).append(move)
		rng = game.rng("surprise")
		groups = [group for group in (sound, punishable) if group]
		return rng.choice(rng.choice(groups)) if groups else None

	def _engine_losses(self, board: chess.Board, count: int) -> dict[chess.Move, int]:
		"""What each of the engine's candidate moves loses against its best one."""
		if self._analyzer is None:
			return {}
		top = self._analyzer.top_lines(board, count)
		if top is None:
			return {}
		sign = 1 if board.turn == chess.WHITE else -1

		def score(line: EngineLine) -> int:
			return sign * line.score_cp

		best = max(score(line) for line in top.lines)
		return {line.moves[0]: best - score(line) for line in top.lines}

	def _surprise_out(self, game: Game) -> SurpriseOut | None:
		before = game.board_before_surprise
		if game.left_ply is None or before is None:
			return None
		move = game.board.move_stack[game.left_ply - 1]
		after = before.copy()
		after.push(move)
		return SurpriseOut(
			ply=game.left_ply,
			move=move_out(before, move),
			opening=self._verdicts.named_opening(position_key(after), game.side),
			loss_cp=self._engine_losses(before, self._rules.surprise_candidates).get(move),
		)

	# --- grading ---------------------------------------------------------------------------

	def _grade_evaluation(self, game: Game, answer: EvaluationBand) -> EvaluationGrade | None:
		if self._analyzer is None or game.board.is_game_over():
			return None
		evaluation = self._analyzer.evaluate(game.board)
		if evaluation is None:
			return None
		sign = 1 if SIDE_COLORS[game.side] == chess.WHITE else -1
		score = sign * evaluation.score_cp
		return EvaluationGrade(
			correct=answer in accepted_bands(score, self._rules),
			band=evaluation_band(score, self._rules),
			score_cp=score,
			mate=sign * evaluation.mate if evaluation.mate is not None else None,
		)

	def _grade_factor(self, quiz: LineQuiz | None, answer: KeyFactor | None) -> FactorGrade | None:
		if quiz is None:
			return None
		return FactorGrade(
			correct=answer in quiz.factors.correct,
			answers=quiz.factors.correct,
			why=self._present.text(quiz.factors.why),
		)

	def _grade_plan(
		self, game: Game, quiz: LineQuiz | None, answer: int | None
	) -> PlanGrade | None:
		if quiz is None:
			return None
		right = _plan_options(game, quiz).index(quiz.plan.correct)
		return PlanGrade(
			correct=answer == right, answer=right, why=self._present.text(quiz.plan.why)
		)


def _ends_at(line: Line, key: str) -> bool:
	return bool(line.played) and line.played[-1].key_after == key


def _plan_options(game: Game, quiz: LineQuiz) -> list[str]:
	"""The plans in the order shown, the same for every request of this game."""
	options = [quiz.plan.correct, *quiz.plan.wrong]
	game.rng("plans").shuffle(options)
	return options


def _quiz_choices(game: Game, quiz: LineQuiz | None) -> PlayQuiz | None:
	if quiz is None:
		return None
	return PlayQuiz(factors=list(get_args(KeyFactor)), plans=_plan_options(game, quiz))
