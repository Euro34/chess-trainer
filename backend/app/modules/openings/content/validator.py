"""Chess and cross-file rules for content. The schema has already checked the structure."""

import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import chess

from app.chess_core.positions import (
	MoveSequenceError,
	PlayedMove,
	board_after,
	parse_move,
	replay,
	side_to_move_at_ply,
)

from .graph import CourseGraph
from .issues import IssueList
from .loader import CourseFiles, relative
from .opening_names import OpeningNames
from .schema import (
	CourseFile,
	ExplainedText,
	LineFile,
	LineQuiz,
	MoveSource,
	Provenance,
	SourcedProvenance,
	SourceEntry,
)

WIKIBOOKS_ROOT = "Chess Opening Theory"
# One title segment: "3. Bc4" (White) or "3...Bc5" (Black), with optional annotations.
WIKIBOOKS_SEGMENT = re.compile(r"^\s*(\d+)\s*(\.\.\.|\.)\s*([^\s!?]+)[!?]*\s*$")
LICHESS_LOCATOR = re.compile(r"^[A-E][0-9]{2} .+$")
CHECK_MARKS = "+#"
# The only locator an engine move source may use: the move is the engine's best move.
ENGINE_LOCATOR = "best move"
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


def _strip_checks(san: str) -> str:
	return san.rstrip(CHECK_MARKS)


def moves_from_wikibooks_title(title: str) -> list[str] | None:
	"""Read the moves encoded in a Chess Opening Theory page title, or None if malformed."""
	root, *segments = title.split("/")
	if root != WIKIBOOKS_ROOT or not segments:
		return None
	moves: list[str] = []
	for ply, segment in enumerate(segments, start=1):
		match = WIKIBOOKS_SEGMENT.match(segment)
		if match is None:
			return None
		number, dots, san = int(match[1]), match[2], match[3]
		expected_dots = "." if ply % 2 == 1 else "..."
		if number != (ply + 1) // 2 or dots != expected_dots:
			return None
		moves.append(san)
	return moves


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
		self._registry = registry
		self._names = names
		self.issues = IssueList()
		self._locations: dict[str, str] = {}

	def validate(self) -> Course | None:
		"""Return the course if it has no errors; issues are in `self.issues` either way."""
		course = self._files.course
		if course is None:
			return None
		course_location = self._location(self._files.directory / "course.yaml")
		if self._files.directory.name != course.id:
			self.issues.error(course_location, f"id '{course.id}' must match the folder name")
		self._check_text(course_location, "summary", course.summary)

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
			self._check_move_sources(location, line, SIDE_COLORS[course.side])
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

	# --- sources and provenance ------------------------------------------------------------

	def _check_move_sources(self, location: str, line: LineFile, color: chess.Color) -> None:
		previous = 0
		for index, source in enumerate(line.move_sources):
			where = f"move_sources[{index}]"
			if source.up_to_ply <= previous:
				self.issues.error(location, f"{where}: up_to_ply must increase")
			if source.up_to_ply > len(line.moves):
				self.issues.error(location, f"{where}: up_to_ply is past the last move")
				continue
			if self._is_engine_source(source):
				self._check_engine_source(location, where, line, index, previous, color)
			else:
				covered = tuple(line.moves[: source.up_to_ply])
				self._check_locator(location, where, source, covered)
			previous = max(previous, source.up_to_ply)
		if previous != len(line.moves):
			self.issues.error(
				location,
				f"move_sources: the last source must cover the final move (ply {len(line.moves)}); "
				"if no source covers the rest, end the line earlier",
			)

	def _is_engine_source(self, source: MoveSource) -> bool:
		entry = self._registry.get(source.id)
		return entry is not None and entry.locator_format == "engine-best-move"

	def _check_engine_source(
		self,
		location: str,
		where: str,
		line: LineFile,
		index: int,
		previous: int,
		color: chess.Color,
	) -> None:
		"""An engine choice may only add the trained side's final move to a sourced line."""
		source = line.move_sources[index]
		if source.locator != ENGINE_LOCATOR:
			self.issues.error(
				location, f"{where}: an engine source's locator must be '{ENGINE_LOCATOR}'"
			)
		if index == 0:
			self.issues.error(location, f"{where}: an engine move must follow a sourced line")
		if index != len(line.move_sources) - 1 or source.up_to_ply != previous + 1:
			self.issues.error(
				location, f"{where}: an engine source may cover only the line's final move"
			)
		if side_to_move_at_ply(source.up_to_ply) != color:
			self.issues.error(location, f"{where}: an engine move must be the trained side's move")

	def _check_locator(
		self, location: str, where: str, source: MoveSource, covered: tuple[str, ...]
	) -> None:
		entry = self._registry.get(source.id)
		if entry is None:
			self.issues.error(location, f"{where}: unknown source '{source.id}'")
			return
		if "moves" not in entry.used_for:
			self.issues.error(location, f"{where}: '{source.id}' is not a source for moves")
			return
		if entry.locator_format == "lichess-openings-name":
			self._check_lichess_locator(location, where, source.locator, covered)
		elif entry.locator_format == "wikibooks-page-title":
			self._check_wikibooks_locator(location, where, source.locator, covered)
		else:
			self.issues.error(location, f"{where}: '{source.id}' has no locator format for moves")

	def _check_lichess_locator(
		self, location: str, where: str, locator: str, covered: tuple[str, ...]
	) -> None:
		if not LICHESS_LOCATOR.match(locator):
			self.issues.error(location, f"{where}: locator must be '<ECO> <exact name>'")
		elif self._names is None:
			self.issues.error(location, f"{where}: opening-name data is not available")
		elif not self._names.has_label(locator):
			self.issues.error(location, f"{where}: no opening named '{locator}'")
		elif not self._names.has_entry(locator, covered):
			self.issues.error(
				location,
				f"{where}: no '{locator}' entry starts with the first {len(covered)} moves",
			)

	def _check_wikibooks_locator(
		self, location: str, where: str, locator: str, covered: tuple[str, ...]
	) -> None:
		title_moves = moves_from_wikibooks_title(locator)
		if title_moves is None:
			self.issues.error(location, f"{where}: not a Chess Opening Theory page title")
			return
		# A deeper page also supports the moves leading to it, so the line may end earlier.
		title_start = [_strip_checks(m) for m in title_moves[: len(covered)]]
		if title_start != [_strip_checks(m) for m in covered]:
			self.issues.error(
				location,
				f"{where}: the page title does not start with the first {len(covered)} moves",
			)

	def _check_line_texts(self, location: str, line: LineFile) -> None:
		summary = line.summary
		self._check_text(location, "summary.why_good", summary.why_good)
		self._check_text(location, "summary.main_idea", summary.main_idea)
		if summary.plans is not None:
			self._check_text(location, "summary.plans", summary.plans)
		if line.quiz is not None:
			self._check_quiz(location, line.quiz)
		for index, note in enumerate(line.notes):
			self._check_provenance(location, f"notes[{index}]", note.provenance)
		for index, mistake in enumerate(line.mistakes):
			self._check_provenance(location, f"mistakes[{index}]", mistake.provenance)

	def _check_quiz(self, location: str, quiz: LineQuiz) -> None:
		self._check_text(location, "quiz.factors.why", quiz.factors.why)
		self._check_text(location, "quiz.plan.why", quiz.plan.why)
		if len(set(quiz.factors.correct)) != len(quiz.factors.correct):
			self.issues.error(location, "quiz.factors: a factor is listed twice")
		options = [option.casefold() for option in (quiz.plan.correct, *quiz.plan.wrong)]
		if len(set(options)) != len(options):
			self.issues.error(location, "quiz.plan: two options are the same")

	def _check_text(self, location: str, field: str, text: ExplainedText) -> None:
		self._check_provenance(location, field, text.provenance)

	def _check_provenance(self, location: str, field: str, provenance: Provenance) -> None:
		if not isinstance(provenance, SourcedProvenance):
			return
		entry = self._registry.get(provenance.source_id)
		if entry is None:
			self.issues.error(location, f"{field}: unknown source '{provenance.source_id}'")
		elif "explanations" not in entry.used_for:
			self.issues.error(
				location, f"{field}: '{provenance.source_id}' is not a source for explanations"
			)
		elif not any(str(provenance.url).startswith(prefix) for prefix in entry.url_prefixes):
			self.issues.error(location, f"{field}: url is not a page of '{provenance.source_id}'")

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
