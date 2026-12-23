"""Judging the trained side's move and choosing the opponent's reply.

The API is stateless: every request carries the course, line, mode and all moves played. The
order of the checks is part of the design (docs/ARCHITECTURE.md, "Move judging"). What this
course's content says comes before the general opening-name table, which names thousands of
positions and would otherwise hide more specific answers:

1. expected        the line's move, or any move reaching a later position of the same line
2. side_line       reaches a position of another line of this course
3. known_mistake   listed in the content for this position
4. other_opening   reaches a position of another course
5. move_order      a later move of this line played too early, judged harmless by the engine
6. other_opening   reaches a named position in the opening-name table
7. playable / engine_mistake / unknown   decided by the engine, or unknown without it

Mixed practice (mode "mixed") accepts any course move: a move into another line of the course
counts as `expected` and training follows that line. The opponent then picks at random among
the lines that pass through the position, so the set of possible lines narrows as moves are
played.
"""

import random
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from functools import cache

import chess

from app.chess_core.analysis import MoveAssessor
from app.chess_core.engine import MoveAssessment
from app.chess_core.positions import position_key, side_to_move_at_ply
from app.core.errors import AppError

from .content.catalog import Catalog
from .content.graph import LinePosition
from .content.schema import Mistake
from .content.validator import Course, Line
from .presenters import ContentPresenter
from .schemas import (
	EngineOut,
	JudgeMoveRequest,
	JudgeMoveResponse,
	JudgeResult,
	LineRef,
	MistakeOut,
	MoveOut,
	NoteOut,
	OpeningRef,
	OpponentMoveResponse,
	OpponentReply,
	TrainingPosition,
	TrainingProgress,
)

SIDE_COLORS = {"white": chess.WHITE, "black": chess.BLACK}
COUNTS_AS_MISTAKE: frozenset[JudgeResult] = frozenset({"known_mistake", "engine_mistake"})
HTTP_NOT_FOUND = 404
HTTP_CONFLICT = 409
HTTP_UNPROCESSABLE = 422

# Picks the line the opponent follows in mixed practice. Tests pass a fixed choice.
type LineChooser = Callable[[Sequence[LinePosition]], LinePosition]


def move_out(board: chess.Board, move: chess.Move) -> MoveOut:
	"""A move in UCI and SAN, for the position `board` (before the move)."""
	return MoveOut(uci=move.uci(), san=board.san(move))


def line_positions(line: Line) -> list[str]:
	"""Position keys along a line: index i is the position after i moves of the line."""
	if not line.played:
		return []
	return [move.key_before for move in line.played] + [line.played[-1].key_after]


@dataclass(frozen=True)
class Situation:
	"""A request, checked and replayed: the position on the board and where the line stands."""

	course: Course
	line: Line
	board: chess.Board
	line_ply: int
	mode: str

	@property
	def trained_color(self) -> chess.Color:
		"""The colour the user plays."""
		return SIDE_COLORS[self.course.file.side]


@dataclass(frozen=True)
class EngineVerdict:
	"""A complete engine assessment of the move, ready to show."""

	assessment: MoveAssessment
	view: EngineOut


class MoveJudge:
	"""Applies the judging rules to one course catalog."""

	def __init__(
		self,
		catalog: Catalog,
		presenter: ContentPresenter,
		assessor: MoveAssessor | None,
		engine_name: Callable[[], str | None],
		playable_loss_cp: int,
		choose_line: LineChooser | None = None,
	) -> None:
		self._catalog = catalog
		self._present = presenter
		self._assessor = assessor
		self._engine_name = engine_name
		self._playable_loss_cp = playable_loss_cp
		self._choose_line = choose_line or random.Random().choice

	# --- public ----------------------------------------------------------------------------

	def judge(self, request: JudgeMoveRequest) -> JudgeMoveResponse:
		"""Judge the trained side's move in the position after `request.moves`."""
		situation = self._situation(request)
		self._require_turn(situation, trained=True)
		board = situation.board
		move = _parse_move(board, request.move, len(request.moves) + 1)
		after = board.copy()
		after.push(move)
		key_after = position_key(after)

		# One engine search at most per request, and only for the checks that need it.
		@cache
		def engine() -> EngineVerdict | None:
			return self._engine_verdict(board, move)

		line = situation.line
		expected = line.played[situation.line_ply]
		answer = _Answer(
			board, move, move_out(board, expected.move), self._continue_allowed(situation)
		)

		later_ply = self._later_line_ply(line, situation.line_ply, key_after)
		if move == expected.move or later_ply is not None:
			reached = situation.line_ply + 1 if move == expected.move else later_ply
			assert reached is not None
			return answer.expected(
				note=None if later_ply is not None else self._present.note(line, reached),
				resynced=later_ply is not None,
				progress=self._progress(situation, line, after, reached),
			)

		side_line = self._side_line(situation, key_after)
		if side_line is not None and situation.mode == "mixed":
			target, target_ply = side_line
			return answer.expected(
				note=self._present.note(target, target_ply),
				resynced=False,
				progress=self._progress(situation, target, after, target_ply),
			)
		if side_line is not None:
			target, target_ply = side_line
			progress = None
			if answer.continue_allowed:
				progress = self._progress(situation, target, after, target_ply)
			return answer.side_line(LineRef(id=target.file.id, name=target.file.name), progress)

		mistake = self._known_mistake(situation, move)
		if mistake is not None:
			return answer.known_mistake(self._mistake_out(board, move, mistake))

		opening = self._other_course(situation.course, key_after)
		if opening is not None:
			return answer.other_opening(opening, self._view(engine()))

		if self._is_later_line_move(situation, move):
			verdict = engine()
			# Without the engine, or if it costs too much, the later checks decide.
			if verdict is not None and verdict.assessment.loss_cp <= self._playable_loss_cp:
				return answer.engine_based("move_order", verdict.view)

		opening = self._named_opening(key_after)
		if opening is not None:
			return answer.other_opening(opening, self._view(engine()))

		verdict = engine()
		if verdict is None:
			return answer.engine_based("unknown", None)
		if verdict.assessment.loss_cp <= self._playable_loss_cp:
			return answer.engine_based("playable", verdict.view)
		return answer.engine_based("engine_mistake", verdict.view)

	def opponent_move(self, request: TrainingPosition) -> OpponentMoveResponse:
		"""The opponent's next move in the line, e.g. White's first move for a Black course."""
		situation = self._situation(request)
		if situation.line_ply < len(situation.line.played):
			self._require_turn(situation, trained=False)
		progress = self._progress(situation, situation.line, situation.board, situation.line_ply)
		return OpponentMoveResponse(**progress.model_dump())

	# --- request checks --------------------------------------------------------------------

	def _situation(self, request: TrainingPosition) -> Situation:
		course = self._catalog.courses.get(request.course_id)
		if course is None:
			raise AppError(HTTP_NOT_FOUND, "course_not_found", f"No course '{request.course_id}'.")
		line = course.lines.get(request.line_id)
		if line is None:
			raise AppError(
				HTTP_NOT_FOUND, "line_not_found", f"Course has no line '{request.line_id}'."
			)
		board = chess.Board()
		for index, uci in enumerate(request.moves):
			board.push(_parse_move(board, uci, index + 1))
		positions = line_positions(line)
		key = position_key(board)
		if key not in positions:
			raise AppError(
				HTTP_CONFLICT,
				"position_not_in_line",
				"The moves played do not reach a position of this line.",
			)
		return Situation(course, line, board, positions.index(key), request.mode)

	@staticmethod
	def _require_turn(situation: Situation, *, trained: bool) -> None:
		if situation.line_ply >= len(situation.line.played):
			raise AppError(HTTP_CONFLICT, "line_finished", "This line has no more moves.")
		trained_to_move = situation.board.turn == situation.trained_color
		if trained_to_move != trained:
			whose = "the trained side's" if trained else "the opponent's"
			raise AppError(HTTP_CONFLICT, "wrong_turn", f"It is not {whose} turn.")

	@staticmethod
	def _continue_allowed(situation: Situation) -> bool:
		# Review mode: a due line must be finished, not swapped for another (decision 3).
		return situation.mode != "review"

	# --- the checks ------------------------------------------------------------------------

	@staticmethod
	def _later_line_ply(line: Line, line_ply: int, key_after: str) -> int | None:
		"""A later position of the same line reached by another move order (re-sync)."""
		positions = line_positions(line)
		for ply in range(line_ply + 2, len(positions)):
			if positions[ply] == key_after:
				return ply
		return None

	def _side_line(self, situation: Situation, key_after: str) -> tuple[Line, int] | None:
		course = situation.course
		node = course.graph.node(key_after)
		if node is None:
			return None
		candidates = [
			occurrence
			for occurrence in node.occurrences
			if occurrence.line_id != situation.line.file.id
		]
		if not candidates:
			return None
		best = min(candidates, key=lambda occurrence: _preference(course, occurrence.line_id))
		# Occurrences store the next ply (1-based); the line has played next_ply - 1 moves.
		return course.lines[best.line_id], best.next_ply - 1

	@staticmethod
	def _known_mistake(situation: Situation, move: chess.Move) -> tuple[Line, Mistake] | None:
		"""A mistake listed for this position in any line of the course."""
		key = position_key(situation.board)
		for line in situation.course.lines.values():
			for mistake in line.file.mistakes:
				if line.played[mistake.ply - 1].key_before != key:
					continue
				if situation.board.san(move) == mistake.move:
					return line, mistake
		return None

	@staticmethod
	def _view(verdict: EngineVerdict | None) -> EngineOut | None:
		"""The engine's view, if it could answer: the evaluation where the opening is reached."""
		return verdict.view if verdict else None

	def _other_course(self, course: Course, key_after: str) -> OpeningRef | None:
		"""A position of another course, named after that course and its preferred line."""
		for other in self._catalog.courses.values():
			if other.file.id == course.file.id:
				continue
			node = other.graph.node(key_after)
			if node is None or not node.occurrences:
				continue
			line_id = min(
				(occurrence.line_id for occurrence in node.occurrences),
				key=lambda line_id: _preference(other, line_id),
			)
			line_name = other.lines[line_id].file.name
			return OpeningRef(
				name=f"{other.file.name}: {line_name}",
				eco=None,
				course_id=other.file.id,
				line_id=line_id,
			)
		return None

	def _named_opening(self, key_after: str) -> OpeningRef | None:
		"""A position named in the opening-name table (the first name if it has several)."""
		named = self._catalog.opening_names.named_at(key_after)
		if not named:
			return None
		first = named[0]
		return OpeningRef(name=first.name, eco=first.eco, course_id=None, line_id=None)

	@staticmethod
	def _is_later_line_move(situation: Situation, move: chess.Move) -> bool:
		"""One of the trained side's later moves in this line, played too early."""
		later = situation.line.played[situation.line_ply + 1 :]
		return any(
			played.move == move
			for played in later
			if side_to_move_at_ply(played.ply) == situation.trained_color
		)

	# --- building answers ------------------------------------------------------------------

	def _progress(
		self, situation: Situation, line: Line, board: chess.Board, line_ply: int
	) -> TrainingProgress:
		"""Play the opponent's next line move, if any, and describe where training stands."""
		course = situation.course
		if situation.mode == "mixed" and board.turn != situation.trained_color:
			line, line_ply = self._mixed_line(course, board)
		position = board.copy()
		reply = None
		if line_ply < len(line.played):
			played = line.played[line_ply]
			reply = OpponentReply(
				move=move_out(position, played.move),
				note=self._present.note(line, line_ply + 1),
			)
			position.push(played.move)
			line_ply += 1
		node = course.graph.node(position_key(position))
		candidates = sorted(
			{occurrence.line_id for occurrence in node.occurrences} if node else set(),
			key=lambda line_id: _preference(course, line_id),
		)
		return TrainingProgress(
			line_id=line.file.id,
			line_ply=line_ply,
			line_complete=line_ply >= len(line.played),
			opponent_reply=reply,
			candidate_line_ids=candidates,
		)

	def _mixed_line(self, course: Course, board: chess.Board) -> tuple[Line, int]:
		"""Mixed practice: a random line through this position, and how far it has got.

		Lines that end here are candidates too, so every line can be completed.
		"""
		node = course.graph.node(position_key(board))
		# The request was checked to be in a line, so the node exists; guard anyway.
		if node is None or not node.occurrences:
			raise AppError(HTTP_CONFLICT, "position_not_in_line", "No course line is here.")
		unique = {occurrence.line_id: occurrence for occurrence in node.occurrences}
		ordered = sorted(unique.values(), key=lambda item: _preference(course, item.line_id))
		chosen = self._choose_line(ordered)
		return course.lines[chosen.line_id], chosen.next_ply - 1

	def _mistake_out(
		self, board: chess.Board, move: chess.Move, found: tuple[Line, Mistake]
	) -> MistakeOut:
		_, mistake = found
		position = board.copy()
		position.push(move)
		refutation: list[MoveOut] = []
		for san in mistake.refutation:
			reply = position.parse_san(san)
			refutation.append(move_out(position, reply))
			position.push(reply)
		return MistakeOut(
			title=mistake.title,
			reason=mistake.reason,
			refutation=refutation,
			provenance=self._present.provenance(mistake.provenance),
		)

	def _engine_verdict(self, board: chess.Board, move: chess.Move) -> EngineVerdict | None:
		if self._assessor is None:
			return None
		assessment = self._assessor.assess(board, move)
		if assessment is None:
			return None
		after = board.copy()
		after.push(move)
		reply = assessment.reply
		view = EngineOut(
			engine_name=self._engine_name() or "engine",
			depth=assessment.depth,
			best_move=move_out(board, assessment.best_move),
			best_score_cp=assessment.best_score_cp,
			best_mate=assessment.best_mate,
			move_score_cp=assessment.move_score_cp,
			move_mate=assessment.move_mate,
			loss_cp=assessment.loss_cp,
			costly=assessment.loss_cp > self._playable_loss_cp,
			reply=move_out(after, reply) if reply and reply in after.legal_moves else None,
		)
		return EngineVerdict(assessment, view)


@dataclass(frozen=True)
class _Answer:
	"""Builds responses for one judged move, filling the fields every result shares."""

	board: chess.Board
	move: chess.Move
	expected_move: MoveOut
	continue_allowed: bool

	def _response(self, result: JudgeResult, **fields: object) -> JudgeMoveResponse:
		values: dict[str, object] = {
			"result": result,
			"counts_as_mistake": result in COUNTS_AS_MISTAKE,
			"move": move_out(self.board, self.move),
			"expected_move": None if result == "expected" else self.expected_move,
			"note": None,
			"resynced": False,
			"side_line": None,
			"continue_allowed": self.continue_allowed,
			"other_opening": None,
			"mistake": None,
			"engine": None,
			"progress": None,
		}
		values.update(fields)
		return JudgeMoveResponse.model_validate(values)

	def expected(
		self, note: NoteOut | None, resynced: bool, progress: TrainingProgress
	) -> JudgeMoveResponse:
		return self._response("expected", note=note, resynced=resynced, progress=progress)

	def side_line(self, line: LineRef, progress: TrainingProgress | None) -> JudgeMoveResponse:
		return self._response("side_line", side_line=line, progress=progress)

	def known_mistake(self, mistake: MistakeOut) -> JudgeMoveResponse:
		return self._response("known_mistake", mistake=mistake)

	def other_opening(self, opening: OpeningRef, engine: EngineOut | None) -> JudgeMoveResponse:
		return self._response("other_opening", other_opening=opening, engine=engine)

	def engine_based(self, result: JudgeResult, engine: EngineOut | None) -> JudgeMoveResponse:
		return self._response(result, engine=engine)


def _preference(course: Course, line_id: str) -> tuple[int, int]:
	"""Where several lines match: the main line first, then line_order."""
	is_main = line_id == course.file.main_line_id
	return (0 if is_main else 1, course.file.line_order.index(line_id))


def _parse_move(board: chess.Board, uci: str, ply: int) -> chess.Move:
	"""A legal move in this position, or a 422 error naming the ply."""
	try:
		move = chess.Move.from_uci(uci)
	except chess.InvalidMoveError:
		move = None
	if move is None or move not in board.legal_moves:
		raise AppError(
			HTTP_UNPROCESSABLE,
			"illegal_move",
			f"Move {ply} ({uci}) is not legal in that position.",
			{"ply": ply, "move": uci},
		)
	return move
