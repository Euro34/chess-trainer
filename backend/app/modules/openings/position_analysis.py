"""Free analysis: what theory and the engine say about any position and the move that led to it.

Unlike a game it takes no side: it looks into the courses for White and for Black, and judges the
moves of both players.
"""

import chess

from app.chess_core.positions import position_key

from .content.validator import Course
from .play_game import PlayContext
from .play_review import GameReviewer
from .play_schemas import (
	AnalysisRequest,
	CourseNote,
	CourseRef,
	MoveCheckRequest,
	PositionTheory,
	ReviewedMove,
	TrapInfo,
)
from .schemas import TextOut
from .verdicts import line_preference, parse_uci_move, side_to_move

# How many courses may comment on one move; early moves are in most of them.
MAX_NOTES = 3


class PositionAnalyst:
	"""Looks up positions and checks moves outside a game."""

	def __init__(self, context: PlayContext) -> None:
		self._catalog = context.catalog
		self._present = context.present
		self._theory = context.theory
		self._reviewer = GameReviewer(context)

	def theory(self, request: AnalysisRequest) -> PositionTheory:
		"""Everything theory knows about the position after the moves."""
		board = _replay(request.moves)
		return PositionTheory(
			opening=self._theory.opening_so_far(request.side, board),
			moves=self._theory.sound_moves(None, board),
			notes=self._notes(board),
			trap=self._trap(board),
		)

	def check_last_move(self, request: MoveCheckRequest) -> ReviewedMove:
		"""The verdict on the last move."""
		board = _replay(request.moves)
		move = board.pop()
		return self._reviewer.check_move(None, board, move)

	def _notes(self, board: chess.Board) -> list[CourseNote]:
		"""What the courses say about the last move, one note per course and no text twice."""
		if not board.move_stack:
			return []
		before = board.copy()
		move = before.pop()
		notes: dict[str, CourseNote] = {}
		for course, node in self._theory.book(None, position_key(before)):
			edge = node.edges.get(move.uci())
			text = self._note(course, position_key(before), edge.line_ids) if edge else None
			if text is not None:
				ref = CourseRef(id=course.file.id, name=course.file.name)
				notes.setdefault(text.text, CourseNote(course=ref, note=text))
		return list(notes.values())[:MAX_NOTES]

	def _note(self, course: Course, key_before: str, line_ids: list[str]) -> TextOut | None:
		"""The note of the course's most important line that has one for this move."""
		for line_id in sorted(line_ids, key=lambda item: line_preference(course, item)):
			line = course.lines[line_id]
			ply = next(move.ply for move in line.played if move.key_before == key_before)
			note = self._present.note(line, ply)
			if note is not None:
				return TextOut(text=note.text, provenance=note.provenance)
		return None

	def _trap(self, board: chess.Board) -> TrapInfo | None:
		"""The trap the last move sets for the player whose turn it is."""
		trap = self._catalog.traps.set_at(side_to_move(board), position_key(board))
		return self._present.trap(trap, board) if trap else None


def _replay(moves: list[str]) -> chess.Board:
	"""The board after the moves, or a 422 error naming the first illegal one."""
	board = chess.Board()
	for index, uci in enumerate(moves):
		board.push(parse_uci_move(board, uci, index + 1))
	return board
