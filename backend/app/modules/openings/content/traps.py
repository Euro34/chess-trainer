"""Validated traps, and lookup of what they play in a position."""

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

from .issues import IssueList
from .loader import relative
from .opening_names import OpeningNames
from .schema import SourceEntry, TrapFile, TrapMistake
from .source_checks import SourceChecker
from .validator import SIDE_COLORS, Course


@dataclass(frozen=True)
class Trap:
	"""A validated trap with its replayed moves."""

	file: TrapFile
	played: tuple[PlayedMove, ...]

	@property
	def key(self) -> str:
		"""The position after the trap is set."""
		return self.played[-1].key_after


class TrapBook:
	"""All traps, by the position they pass through. Built once at startup."""

	def __init__(self, traps: Iterable[Trap]) -> None:
		self.traps = {trap.file.id: trap for trap in traps}
		self._next: dict[tuple[str, str], list[tuple[Trap, chess.Move]]] = {}
		self._set: dict[tuple[str, str], Trap] = {}
		for trap in self.traps.values():
			setter = not SIDE_COLORS[trap.file.against]
			self._set[(trap.file.against, trap.key)] = trap
			for move in trap.played:
				if side_to_move_at_ply(move.ply) == setter:
					key = (trap.file.against, move.key_before)
					self._next.setdefault(key, []).append((trap, move.move))

	def next_moves(self, against: str, key: str) -> list[tuple[Trap, chess.Move]]:
		"""The traps against this side that go through a position, with their next move."""
		return self._next.get((against, key), [])

	def through(self, course: Course) -> list[Trap]:
		"""The traps against the course's side that pass through the position where it starts."""
		return [
			trap
			for trap in self.traps.values()
			if trap.file.against == course.file.side
			and course.entry_key in {move.key_after for move in trap.played}
		]

	def set_at(self, against: str, key: str) -> Trap | None:
		"""The trap that has just been set in this position."""
		return self._set.get((against, key))


class TrapValidator:
	"""Checks trap files against the chess rules, the sources and the courses."""

	def __init__(
		self,
		content_dir: Path,
		registry: dict[str, SourceEntry],
		names: OpeningNames,
		courses: dict[str, Course],
	) -> None:
		self._content_dir = content_dir
		self._registry = registry
		self._names = names
		self._courses = courses
		self.issues = IssueList()

	def validate(self, files: Iterable[tuple[Path, TrapFile]]) -> list[Trap]:
		"""Every trap without errors. Issues are in `self.issues`."""
		traps: list[Trap] = []
		for path, file in files:
			location = relative(path, self._content_dir)
			issues = IssueList()
			trap = self._validate_one(location, path, file, issues)
			if trap and any(
				(other.file.against, other.key) == (file.against, trap.key) for other in traps
			):
				issues.error(location, "another trap ends in the same position")
			self.issues.extend(issues.items)
			if trap and not issues.has_errors:
				traps.append(trap)
		return traps

	def _validate_one(
		self, location: str, path: Path, file: TrapFile, issues: IssueList
	) -> Trap | None:
		if path.stem != file.id:
			issues.error(location, f"id '{file.id}' must match the file name")
		try:
			played = replay(file.moves)
		except MoveSequenceError as error:
			issues.error(location, f"moves: {error}")
			return None
		for move in played:
			if move.written_san != move.canonical_san:
				issues.error(location, f"moves: write ply {move.ply} as '{move.canonical_san}'")
		if side_to_move_at_ply(len(played)) == SIDE_COLORS[file.against]:
			issues.error(location, "moves: the last move must be the opponent's, it sets the trap")
		sources = SourceChecker(self._registry, self._names, issues)
		sources.move_sources(location, file.moves, file.move_sources, "trap-moves", None)
		sources.text(location, "idea", file.idea)
		sources.text(location, "answer", file.answer)
		self._check_popularity(location, file, issues)
		self._check_replies(location, file, sources, issues)
		return Trap(file, tuple(played))

	def _check_popularity(self, location: str, file: TrapFile, issues: IssueList) -> None:
		popularity = file.popularity
		entry = self._registry.get(popularity.source_id)
		if entry is None or "popularity" not in entry.used_for:
			issues.error(
				location, f"popularity: '{popularity.source_id}' is not a source for popularity"
			)
		elif not any(str(popularity.url).startswith(prefix) for prefix in entry.url_prefixes):
			issues.error(location, f"popularity: url is not a page of '{popularity.source_id}'")
		if file.fall_share > 1:
			issues.error(location, "mistakes: the shares add up to more than 1")

	def _check_replies(
		self, location: str, file: TrapFile, sources: SourceChecker, issues: IssueList
	) -> None:
		board = board_after(file.moves)
		ply = len(file.moves) + 1
		seen: set[chess.Move] = set()
		for index, mistake in enumerate(file.mistakes):
			where = f"mistakes[{index}]"
			sources.provenance(location, where, mistake.provenance)
			move = self._reply(location, where, board, mistake.move, ply, issues)
			if move is None:
				continue
			if move in seen:
				issues.error(location, f"{where}: this move is listed twice")
			seen.add(move)
			self._check_refutation(location, where, board, move, mistake, issues)
			if course := self._course_playing(file.against, file, move):
				issues.error(location, f"{where}: '{course}' plays this move")
		answer = self._reply(location, "answer", board, file.answer.move, ply, issues)
		if answer in seen:
			issues.error(location, "answer: this move is listed as a mistake")

	@staticmethod
	def _reply(
		location: str, where: str, board: chess.Board, san: str, ply: int, issues: IssueList
	) -> chess.Move | None:
		try:
			move = parse_move(board, san, ply)
		except MoveSequenceError as error:
			issues.error(location, f"{where}: {error}")
			return None
		if board.san(move) != san:
			issues.error(location, f"{where}: write the move as '{board.san(move)}'")
		return move

	@staticmethod
	def _check_refutation(
		location: str,
		where: str,
		board: chess.Board,
		move: chess.Move,
		mistake: TrapMistake,
		issues: IssueList,
	) -> None:
		after = board.copy()
		after.push(move)
		try:
			refutation = replay(mistake.refutation, after, first_ply=board.ply() + 2)
		except MoveSequenceError as error:
			issues.error(location, f"{where}.refutation: {error}")
			return
		for played in refutation:
			if played.written_san != played.canonical_san:
				issues.error(
					location,
					f"{where}.refutation: write ply {played.ply} as '{played.canonical_san}'",
				)

	def _course_playing(self, side: str, file: TrapFile, move: chess.Move) -> str | None:
		"""A course for `side` that plays this reply; a course move cannot be a mistake."""
		key = replay(file.moves)[-1].key_after
		for course_id, course in self._courses.items():
			if course.file.side == side and move.uci() in course.graph.course_moves(key):
				return course_id
		return None
