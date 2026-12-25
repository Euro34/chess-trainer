"""Chess and cross-file rules for content. The schema has already checked the structure."""

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import chess

from app.chess_core.positions import (
	MoveSequenceError,
	PlayedMove,
	board_after,
	parse_move,
	position_key,
	replay,
	side_to_move_at_ply,
)

from .graph import CourseGraph
from .issues import IssueList
from .loader import CourseFiles, relative
from .opening_names import OpeningNames
from .schema import CourseFile, LineFile, SourceEntry
from .source_checks import SourceChecker

SIDE_COLORS = {"white": chess.WHITE, "black": chess.BLACK}


@dataclass(frozen=True)
class Line:
	"""A validated line with its replayed moves."""

	file: LineFile
	played: tuple[PlayedMove, ...]
	# The first ply where this line differs from its parent (None for the main line).
	branch_ply: int | None


@dataclass(frozen=True)
class Course:
	"""A validated course: its lines in line_order and the merged position graph."""

	file: CourseFile
	lines: dict[str, Line]
	graph: CourseGraph

	@property
	def entry_moves(self) -> tuple[PlayedMove, ...]:
		"""The moves every line of the course shares: the course starts after them."""
		first, *others = (line.played for line in self.lines.values())
		shared = min((common_prefix_length(first, played) for played in others), default=len(first))
		return first[:shared]

	@property
	def entry_key(self) -> str:
		"""The position where the course starts."""
		moves = self.entry_moves
		return moves[-1].key_after if moves else position_key(chess.Board())

	@property
	def entry_fen(self) -> str:
		"""The full FEN of the position where the course starts, for showing it on a board."""
		return board_after([move.canonical_san for move in self.entry_moves]).fen()


def common_prefix_length(first: Iterable[PlayedMove], second: Iterable[PlayedMove]) -> int:
	"""How many opening moves two replayed lines share."""
	count = 0
	for a, b in zip(first, second, strict=False):
		if a.move != b.move:
			break
		count += 1
	return count


class CourseValidator:
	"""Validates one course folder and builds its graph."""

	def __init__(
		self,
		files: CourseFiles,
		content_dir: Path,
		registry: dict[str, SourceEntry],
		names: OpeningNames | None,
	) -> None:
		self._files = files
		self._content_dir = content_dir
		self.issues = IssueList()
		self._sources = SourceChecker(registry, names, self.issues)
		self._locations: dict[str, str] = {}

	def validate(self) -> Course | None:
		"""Return the course if it has no errors; issues are in `self.issues` either way."""
		course = self._files.course
		if course is None:
			return None
		course_location = self._location(self._files.directory / "course.yaml")
		if self._files.directory.name != course.id:
			self.issues.error(course_location, f"id '{course.id}' must match the folder name")
		self._sources.text(course_location, "summary", course.summary)

		lines = self._replay_lines(course)
		self._check_line_order(course_location, course, lines)
		branch_plies = self._check_parents(lines)
		graph = CourseGraph()
		for line_id in course.line_order:
			if line_id in lines:
				graph.add_line(line_id, list(lines[line_id][1]))
		color = SIDE_COLORS[course.side]
		for location, (file, played) in self._located(lines):
			self._check_mistakes(location, file, played, color, graph)
		self._warn_on_trained_side_choices(graph, color)

		if self.issues.has_errors:
			return None
		ordered = {
			line_id: Line(lines[line_id][0], lines[line_id][1], branch_plies.get(line_id))
			for line_id in course.line_order
		}
		return Course(course, ordered, graph)

	# --- lines -----------------------------------------------------------------------------

	def _replay_lines(
		self, course: CourseFile
	) -> dict[str, tuple[LineFile, tuple[PlayedMove, ...]]]:
		lines: dict[str, tuple[LineFile, tuple[PlayedMove, ...]]] = {}
		for path, line in self._files.lines:
			location = self._location(path)
			if path.stem != line.id:
				self.issues.error(location, f"id '{line.id}' must match the file name")
			if line.course_id != course.id:
				self.issues.error(location, f"course_id '{line.course_id}' must be '{course.id}'")
			if line.id in lines:
				self.issues.error(location, f"duplicate line id '{line.id}'")
				continue
			self._check_line_texts(location, line)
			self._check_notes(location, line)
			played = self._replay_line(location, line)
			if played is None:
				continue
			self._check_quiz(location, line)
			self._sources.move_sources(
				location, line.moves, line.move_sources, "moves", SIDE_COLORS[course.side]
			)
			lines[line.id] = (line, played)
			self._locations[line.id] = location
		return lines

	def _replay_line(self, location: str, line: LineFile) -> tuple[PlayedMove, ...] | None:
		try:
			played = replay(line.moves)
		except MoveSequenceError as error:
			self.issues.error(location, f"moves: {error}")
			return None
		for move in played:
			if move.written_san != move.canonical_san:
				self.issues.error(
					location,
					f"moves: ply {move.ply} is written '{move.written_san}'; "
					f"use '{move.canonical_san}'",
				)
		return tuple(played)

	def _check_notes(self, location: str, line: LineFile) -> None:
		seen: set[int] = set()
		for index, note in enumerate(line.notes):
			if note.ply > len(line.moves):
				self.issues.error(location, f"notes[{index}]: ply {note.ply} is past the last move")
			if note.ply in seen:
				self.issues.error(
					location, f"notes[{index}]: more than one note for ply {note.ply}"
				)
			seen.add(note.ply)

	def _check_line_texts(self, location: str, line: LineFile) -> None:
		summary = line.summary
		self._sources.text(location, "summary.why_good", summary.why_good)
		self._sources.text(location, "summary.main_idea", summary.main_idea)
		if summary.plans is not None:
			self._sources.text(location, "summary.plans", summary.plans)
		for index, note in enumerate(line.notes):
			self._sources.provenance(location, f"notes[{index}]", note.provenance)
		for index, mistake in enumerate(line.mistakes):
			self._sources.provenance(location, f"mistakes[{index}]", mistake.provenance)

	def _check_quiz(self, location: str, line: LineFile) -> None:
		quiz = line.quiz
		if board_after(line.moves).is_game_over():
			if quiz is not None:
				self.issues.error(
					location, "quiz: the line ends the game, so there is no plan to ask"
				)
			return
		if quiz is None:
			self.issues.error(location, "quiz: every line needs questions about its last position")
			return
		self._sources.text(location, "quiz.advantages.why", quiz.advantages.why)
		self._sources.text(location, "quiz.plan.why", quiz.plan.why)
		listed = [*quiz.advantages.correct, *quiz.advantages.arguable]
		if len(set(listed)) != len(listed):
			self.issues.error(location, "quiz.advantages: an advantage is listed twice")
		if "none" in listed and quiz.advantages.correct != ["none"]:
			self.issues.error(location, "quiz.advantages: 'none' must be the only correct answer")
		options = [option.casefold() for option in (quiz.plan.correct, *quiz.plan.wrong)]
		if len(set(options)) != len(options):
			self.issues.error(location, "quiz.plan: two options are the same")

	# --- course structure ------------------------------------------------------------------

	def _check_line_order(
		self,
		location: str,
		course: CourseFile,
		lines: dict[str, tuple[LineFile, tuple[PlayedMove, ...]]],
	) -> None:
		order = course.line_order
		for line_id in {line_id for line_id in order if order.count(line_id) > 1}:
			self.issues.error(location, f"line_order lists '{line_id}' more than once")
		known_ids = {line.id for _, line in self._files.lines}
		for line_id in order:
			if line_id not in known_ids:
				self.issues.error(location, f"line_order: unknown line '{line_id}'")
		for line_id in sorted(known_ids - set(order)):
			self.issues.error(location, f"line_order is missing line '{line_id}'")
		main_lines = [line.id for _, line in self._files.lines if line.kind == "main"]
		if course.main_line_id not in known_ids:
			self.issues.error(location, f"main_line_id: unknown line '{course.main_line_id}'")
		if main_lines != [course.main_line_id] and course.main_line_id in known_ids:
			self.issues.error(
				location,
				f"exactly one line, '{course.main_line_id}', must have kind 'main' "
				f"(found: {', '.join(main_lines) or 'none'})",
			)

	def _check_parents(
		self, lines: dict[str, tuple[LineFile, tuple[PlayedMove, ...]]]
	) -> dict[str, int]:
		branch_plies: dict[str, int] = {}
		for line_id, (line, played) in lines.items():
			parent_id = line.parent_line_id
			if parent_id is None:
				continue
			location = self._locations[line_id]
			if parent_id == line_id:
				self.issues.error(location, "parent_line_id cannot be the line itself")
				continue
			if parent_id not in lines:
				self.issues.error(location, f"parent_line_id: unknown line '{parent_id}'")
				continue
			parent_played = lines[parent_id][1]
			shared = common_prefix_length(played, parent_played)
			if shared >= len(played):
				self.issues.error(location, f"does not branch from '{parent_id}': no new move")
			elif shared >= len(parent_played):
				self.issues.error(
					location, f"continues after the end of '{parent_id}' instead of branching"
				)
			else:
				branch_plies[line_id] = shared + 1
			if self._has_parent_cycle(line_id, lines):
				self.issues.error(location, "parent_line_id forms a cycle")
		return branch_plies

	@staticmethod
	def _has_parent_cycle(
		start: str, lines: dict[str, tuple[LineFile, tuple[PlayedMove, ...]]]
	) -> bool:
		seen = {start}
		current = lines[start][0].parent_line_id
		while current is not None and current in lines:
			if current in seen:
				return True
			seen.add(current)
			current = lines[current][0].parent_line_id
		return False

	# --- mistakes --------------------------------------------------------------------------

	def _check_mistakes(
		self,
		location: str,
		line: LineFile,
		played: tuple[PlayedMove, ...],
		color: chess.Color,
		graph: CourseGraph,
	) -> None:
		for index, mistake in enumerate(line.mistakes):
			where = f"mistakes[{index}]"
			if mistake.ply > len(played):
				self.issues.error(location, f"{where}: ply {mistake.ply} is past the last move")
				continue
			if side_to_move_at_ply(mistake.ply) != color:
				self.issues.error(location, f"{where}: ply {mistake.ply} is not the trained side's")
				continue
			board = board_after(line.moves[: mistake.ply - 1])
			try:
				move = parse_move(board, mistake.move, mistake.ply)
			except MoveSequenceError as error:
				self.issues.error(location, f"{where}: {error}")
				continue
			if board.san(move) != mistake.move:
				self.issues.error(location, f"{where}: write the move as '{board.san(move)}'")
			if move == played[mistake.ply - 1].move:
				self.issues.error(location, f"{where}: this is the line's own move")
			elif move.uci() in graph.course_moves(played[mistake.ply - 1].key_before):
				self.issues.error(location, f"{where}: this is a course move in this position")
			board.push(move)
			self._check_refutation(location, where, board, mistake.refutation, mistake.ply + 1)

	def _check_refutation(
		self, location: str, where: str, board: chess.Board, moves: list[str], first_ply: int
	) -> None:
		try:
			refutation = replay(moves, board, first_ply=first_ply)
		except MoveSequenceError as error:
			self.issues.error(location, f"{where}.refutation: {error}")
			return
		for move in refutation:
			if move.written_san != move.canonical_san:
				self.issues.error(
					location,
					f"{where}.refutation: write ply {move.ply} as '{move.canonical_san}'",
				)

	def _warn_on_trained_side_choices(self, graph: CourseGraph, color: chess.Color) -> None:
		side_letter = "w" if color == chess.WHITE else "b"
		for node in graph.nodes.values():
			if node.key.split(" ")[1] != side_letter or len(node.edges) < 2:
				continue
			choices = ", ".join(
				f"{edge.san} ({'/'.join(edge.line_ids)})" for edge in node.edges.values()
			)
			self.issues.warning(
				self._location(self._files.directory),
				f"the trained side has several moves in one position: {choices}",
			)

	# --- helpers ---------------------------------------------------------------------------

	def _located(
		self, lines: dict[str, tuple[LineFile, tuple[PlayedMove, ...]]]
	) -> list[tuple[str, tuple[LineFile, tuple[PlayedMove, ...]]]]:
		return [(self._locations[line_id], value) for line_id, value in lines.items()]

	def _location(self, path: Path) -> str:
		return relative(path, self._content_dir)
