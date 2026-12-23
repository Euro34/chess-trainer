"""Describe a played game in terms of our content: its opening name and how it met our courses.

Other modules (My Games) use this through OpeningsService, never directly.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

import chess

from app.chess_core.positions import board_after, position_key, side_to_move_at_ply

from .content.catalog import Catalog
from .content.validator import Course
from .schemas import MoveOut, Side

TraceOutcome = Literal["left", "line_end", "game_end"]
Mover = Literal["me", "opponent"]
SIDE_COLORS: dict[Side, chess.Color] = {"white": chess.WHITE, "black": chess.BLACK}


@dataclass(frozen=True)
class GameOpening:
	"""The deepest position of a game that the opening-name table names."""

	eco: str
	name: str
	ply: int


@dataclass(frozen=True)
class CourseTrace:
	"""How a game went after reaching a course's starting position.

	`left_ply` is the first move that took the game out of the course (None if it never left).
	"""

	course_id: str
	course_name: str
	entered_ply: int
	outcome: TraceOutcome
	left_ply: int | None
	left_by: Mover | None
	played: MoveOut | None
	course_moves: tuple[MoveOut, ...]
	fen_before: str | None
	line_id: str | None


@dataclass(frozen=True)
class GameDescription:
	"""The opening name (None if no row matches) and one trace per course the game entered."""

	opening: GameOpening | None
	traces: tuple[CourseTrace, ...]


@dataclass(frozen=True)
class CourseOpening:
	"""A course and the opening-table name of the position where it starts."""

	course_id: str
	course_name: str
	side: Side
	opening_name: str | None


class GameLookup:
	"""Names games and traces them through courses. Read-only, built per request (cheap)."""

	def __init__(self, catalog: Catalog) -> None:
		self._catalog = catalog

	def describe(self, uci_moves: Sequence[str], side: Side) -> GameDescription:
		"""Replay legal UCI moves (raises ValueError if one is not legal) and describe the game."""
		boards = _replay(uci_moves)
		keys = [position_key(board) for board in boards]
		courses = [course for course in self._catalog.courses.values() if course.file.side == side]
		traces = tuple(
			trace
			for course in sorted(courses, key=lambda course: course.file.id)
			if (trace := _trace(course, boards, keys, uci_moves, SIDE_COLORS[side])) is not None
		)
		return GameDescription(self._opening(keys), traces)

	def course_openings(self) -> list[CourseOpening]:
		"""Every course with the name of its starting position (or the deepest named one before)."""
		out = []
		for course in sorted(self._catalog.courses.values(), key=lambda course: course.file.id):
			start = entry_key(course)
			first = next(iter(course.lines.values())).played
			keys = [first[0].key_before, *(move.key_after for move in first)]
			named = self._opening(keys[: keys.index(start) + 1])
			out.append(
				CourseOpening(
					course.file.id,
					course.file.name,
					course.file.side,
					named.name if named else None,
				)
			)
		return out

	def _opening(self, keys: Sequence[str]) -> GameOpening | None:
		"""Deepest named position: a later position is a more specific name (transpositions too)."""
		names = self._catalog.opening_names
		for ply in range(min(len(keys) - 1, names.max_plies), 0, -1):
			named = names.named_at(keys[ply])
			if named:
				return GameOpening(named[0].eco, named[0].name, ply)
		return None


def _replay(uci_moves: Sequence[str]) -> list[chess.Board]:
	"""Boards before every move and after the last one (index = ply)."""
	board = chess.Board()
	boards = [board.copy(stack=False)]
	for ply, uci in enumerate(uci_moves, start=1):
		move = chess.Move.from_uci(uci)
		if move not in board.legal_moves:
			raise ValueError(f"illegal move {uci} at ply {ply}")
		board.push(move)
		boards.append(board.copy(stack=False))
	return boards


def entry_ply(course: Course) -> int:
	"""How many moves every line of the course shares: the course starts after them."""
	lines = [line.played for line in course.lines.values()]
	shared = 0
	shortest = min(len(played) for played in lines)
	while shared < shortest and len({played[shared].move for played in lines}) == 1:
		shared += 1
	return shared


def entry_key(course: Course) -> str:
	"""The position after the moves every line of the course shares: where the course starts."""
	shared = entry_ply(course)
	first = next(iter(course.lines.values())).played
	return first[shared - 1].key_after if shared else first[0].key_before


def entry_fen(course: Course) -> str:
	"""The full FEN of the position where the course starts, for showing it on a board."""
	first = next(iter(course.lines.values())).played
	return board_after([move.canonical_san for move in first[: entry_ply(course)]]).fen()


def _trace(
	course: Course,
	boards: Sequence[chess.Board],
	keys: Sequence[str],
	uci_moves: Sequence[str],
	my_color: chess.Color,
) -> CourseTrace | None:
	start = entry_key(course)
	if start not in keys:
		return None
	entered = keys.index(start)
	graph = course.graph
	for ply in range(entered, len(uci_moves)):
		node = graph.node(keys[ply])
		if node is None or not node.edges:
			return _finished(course, entered, "line_end")
		uci = uci_moves[ply]
		# A move that is not a course move from here may still transpose into a course position.
		if uci in node.edges or graph.node(keys[ply + 1]) is not None:
			continue
		board = boards[ply]
		move = chess.Move.from_uci(uci)
		mover: Mover = "me" if side_to_move_at_ply(ply + 1) == my_color else "opponent"
		course_moves = tuple(
			MoveOut(uci=edge.uci, san=edge.san)
			for edge in sorted(node.edges.values(), key=lambda edge: edge.san)
		)
		return CourseTrace(
			course_id=course.file.id,
			course_name=course.file.name,
			entered_ply=entered,
			outcome="left",
			left_ply=ply + 1,
			left_by=mover,
			played=MoveOut(uci=uci, san=board.san(move)),
			course_moves=course_moves,
			fen_before=board.fen(),
			line_id=_preferred_line(
				course, [occurrence.line_id for occurrence in node.occurrences]
			),
		)
	last = graph.node(keys[len(uci_moves)])
	outcome: TraceOutcome = "line_end" if last is not None and not last.edges else "game_end"
	return _finished(course, entered, outcome)


def _finished(course: Course, entered: int, outcome: TraceOutcome) -> CourseTrace:
	return CourseTrace(
		course_id=course.file.id,
		course_name=course.file.name,
		entered_ply=entered,
		outcome=outcome,
		left_ply=None,
		left_by=None,
		played=None,
		course_moves=(),
		fen_before=None,
		line_id=None,
	)


def _preferred_line(course: Course, line_ids: Sequence[str]) -> str | None:
	"""The main line if it passes here, else the first in line_order."""
	order = course.file.line_order
	candidates = sorted(
		set(line_ids),
		key=lambda line_id: (line_id != course.file.main_line_id, order.index(line_id)),
	)
	return candidates[0] if candidates else None
