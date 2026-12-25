"""What judging a move needs whatever the training mode: moves, known mistakes, the engine.

Shared by the line trainer (judging.py) and the random opening player (play*.py).
"""

from collections.abc import Callable
from dataclasses import dataclass

import chess

from app.chess_core.analysis import MoveAssessor
from app.chess_core.engine import MoveAssessment
from app.chess_core.positions import position_key
from app.core.errors import AppError

from .content.catalog import Catalog
from .content.opening_names import opening_family
from .content.schema import ListedMistake, Mistake
from .content.validator import Course
from .presenters import ContentPresenter
from .schemas import EngineOut, MistakeOut, MoveOut, OpeningRef, Side

SIDE_COLORS = {"white": chess.WHITE, "black": chess.BLACK}
HTTP_NOT_FOUND = 404
HTTP_CONFLICT = 409
HTTP_UNPROCESSABLE = 422


def side_to_move(board: chess.Board) -> Side:
	"""Whose turn it is."""
	return "white" if board.turn == chess.WHITE else "black"


def move_out(board: chess.Board, move: chess.Move) -> MoveOut:
	"""A move in UCI and SAN, for the position `board` (before the move)."""
	return MoveOut(uci=move.uci(), san=board.san(move))


def parse_uci_move(board: chess.Board, uci: str, ply: int) -> chess.Move:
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


def line_preference(course: Course, line_id: str) -> tuple[int, int]:
	"""Where several lines match: the main line first, then line_order."""
	is_main = line_id == course.file.main_line_id
	return (0 if is_main else 1, course.file.line_order.index(line_id))


def find_known_mistake(course: Course, board: chess.Board, move: chess.Move) -> Mistake | None:
	"""A mistake listed for this position in any line of the course."""
	key = position_key(board)
	for line in course.lines.values():
		for mistake in line.file.mistakes:
			if line.played[mistake.ply - 1].key_before != key:
				continue
			if board.san(move) == mistake.move:
				return mistake
	return None


@dataclass(frozen=True)
class EngineVerdict:
	"""A complete engine assessment of the move, ready to show."""

	assessment: MoveAssessment
	view: EngineOut


class VerdictBuilder:
	"""Builds the parts of an answer that do not depend on the training mode."""

	def __init__(
		self,
		catalog: Catalog,
		presenter: ContentPresenter,
		assessor: MoveAssessor | None,
		engine_name: Callable[[], str | None],
		playable_loss_cp: int,
	) -> None:
		self._catalog = catalog
		self._present = presenter
		self._assessor = assessor
		self._engine_name = engine_name
		self._playable_loss_cp = playable_loss_cp

	def named_opening(
		self, key_after: str, side: Side, current_course_id: str | None = None
	) -> OpeningRef | None:
		"""A position named in the opening-name table (the first name if it has several).

		It comes with the course to look at, if there is one: a course that reaches the position,
		otherwise one about the same opening. Courses for `side` are preferred.
		"""
		named = self._catalog.opening_names.named_at(key_after)
		if not named:
			return None
		first = named[0]
		courses = sorted(
			(c for c in self._catalog.courses.values() if c.file.id != current_course_id),
			key=lambda course: (course.file.side != side, course.file.id),
		)
		reaching = next((c for c in courses if c.graph.node(key_after)), None)
		related = reaching or self._course_about(opening_family(first.name), courses)
		return OpeningRef(
			name=first.name,
			eco=first.eco,
			course_id=related.file.id if related else None,
			course_name=related.file.name if related else None,
			line_id=None,
			course_match=None if related is None else "position" if reaching else "opening",
		)

	def _course_about(self, family: str, courses: list[Course]) -> Course | None:
		"""The first course with a line that belongs to this opening family."""
		names = self._catalog.opening_names
		if not names.is_specific_family(family):
			return None
		for course in courses:
			for line in course.lines.values():
				for move in line.played:
					if any(
						opening_family(n.name) == family for n in names.named_at(move.key_after)
					):
						return course
		return None

	def mistake(self, board: chess.Board, move: chess.Move, mistake: ListedMistake) -> MistakeOut:
		"""A listed mistake with its refutation as playable moves."""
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

	def engine(self, board: chess.Board, move: chess.Move) -> EngineVerdict | None:
		"""The engine's view of a move, or None when it cannot give a trustworthy one."""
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
