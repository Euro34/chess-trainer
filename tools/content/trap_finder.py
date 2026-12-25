"""Find opening traps in games of players rated below 1200.

A trap is a move after which many players choose a reply that loses a lot. Uneven results alone
can have other causes, so a candidate needs both: popularity and results from the Lichess
Opening Explorer, and Stockfish's view of the popular replies.

The search has two parts. `Crawler` collects positions: first along every gambit, trap and
attack named in the opening table, then from the starting position, most promising first. It
stops at a request limit; answers are cached, so a rerun goes on where the last one stopped.
`check_positions` then asks the engine about the positions with uneven results.
"""

import heapq
import itertools
import re
from collections.abc import Callable, Iterable, Iterator, Sequence
from contextlib import suppress
from dataclasses import dataclass
from typing import Protocol

import chess

from app.chess_core.engine import PositionEvaluation
from app.chess_core.positions import position_key
from app.modules.openings.content.catalog import Catalog
from app.modules.openings.content.validator import SIDE_COLORS, Course

from .explorer import MoveStat, PositionStats

COLOR_NAMES = {chess.WHITE: "white", chess.BLACK: "black"}
# Table names that promise something sharp, and well-known attacks beginners meet.
TRAPPY_NAME = re.compile(
	r"trap|gambit|counterattack|fried liver|wayward queen|napoleon|vienna game", re.IGNORECASE
)
# Players rated below 1200 rarely follow theory further than this.
MAX_PLY = 12
# How far the search for one course goes beyond the moves its lines share.
COURSE_SEARCH_PLIES = 8
MIN_GAMES = 500
# A reply below this share is not what players "really choose".
MIN_REPLY_SHARE = 0.10
# Trap moves may be rare: the bot plays them on purpose.
MIN_TRAP_MOVE_SHARE = 0.01
TRAP_MOVES_PER_POSITION = 8
# Paths a user follows less often than this (over all replies on the way) are not explored.
MIN_REACH = 0.03
# The share of the requests kept for exploring beyond the named lines.
EXPLORE_SHARE = 0.4
# How strongly the crawl prefers positions that go well for the side setting the trap.
RESULT_WEIGHT = 6.0
# The setter's points in a position must beat its colour's average by this much ...
MIN_SCORE_GAIN = 0.04
# ... or those after one popular reply by this much.
MIN_REPLY_GAIN = 0.10
MIN_FALL_LOSS_CP = 150
MIN_FALL_SHARE = 0.25
MAX_TRAP_COST_CP = 150
# Replies the engine looks at.
MIN_CHECKED_SHARE = 0.05
# A bigger loss does not make a trap better: the game is decided either way.
MAX_COUNTED_LOSS_CP = 600


class Explorer(Protocol):
	"""Move statistics of beginners' games (a fake in tests)."""

	def beginner_stats(self, uci_moves: Sequence[str]) -> PositionStats: ...

	def is_cached(self, uci_moves: Sequence[str]) -> bool: ...


class Evaluator(Protocol):
	"""What the check needs from an engine session (a fake in tests)."""

	def evaluate(self, board: chess.Board) -> PositionEvaluation: ...


@dataclass(frozen=True)
class TrapPosition:
	"""A position after a possible trap move, with what the other side plays there."""

	moves: tuple[str, ...]
	setter: chess.Color
	# How often players below 1200 follow the path when the setter plays its part.
	reach: float
	# Every reply on the path is a move of the user's courses.
	in_courses: bool
	# The setter's share of the points here minus its colour's average.
	score_gain: float
	# Games that reached the position, and the replies played most.
	games: int
	replies: tuple[MoveStat, ...]


@dataclass(frozen=True)
class CheckedReply:
	"""A popular reply and what the engine says it loses."""

	san: str
	uci: str
	share: float
	loss_cp: int
	setter_score: float


@dataclass(frozen=True)
class TrapCandidate:
	"""A trap position the engine confirmed."""

	position: TrapPosition
	sans: tuple[str, ...]
	name: str | None
	# What the trap move itself costs the setter.
	cost_cp: int
	replies: tuple[CheckedReply, ...]
	best_reply: str

	@property
	def falls(self) -> tuple[CheckedReply, ...]:
		"""The replies that fall into the trap."""
		return tuple(reply for reply in self.replies if reply.loss_cp >= MIN_FALL_LOSS_CP)

	@property
	def fall_share(self) -> float:
		"""The share of players who fall into it."""
		return sum(reply.share for reply in self.falls)

	@property
	def strength(self) -> float:
		"""Average centipawns lost by falling into it: share times loss."""
		return sum(r.share * min(r.loss_cp, MAX_COUNTED_LOSS_CP) for r in self.falls)

	@property
	def is_trap(self) -> bool:
		"""Whether it meets the limits for a trap."""
		return (
			self.position.games >= MIN_GAMES
			and self.cost_cp <= MAX_TRAP_COST_CP
			and self.fall_share >= MIN_FALL_SHARE
		)


def score_for(color: chess.Color, white_score: float) -> float:
	"""A share of the points from one side's view."""
	return white_score if color == chess.WHITE else 1 - white_score


def average_score(stats: Iterable[MoveStat]) -> float:
	"""White's share of the points over several moves."""
	moves = list(stats)
	games = sum(move.games for move in moves)
	return sum(move.white_score() * move.games for move in moves) / games if games else 0.5


def _board(moves: Sequence[str]) -> chess.Board:
	board = chess.Board()
	for uci in moves:
		board.push_uci(uci)
	return board


@dataclass(frozen=True)
class _NamedStep:
	"""A position on a named line, seen by each side as the one setting the traps."""

	moves: tuple[str, ...]
	reach: dict[chess.Color, float]
	in_courses: dict[chess.Color, bool]


class RequestLimitReached(Exception):  # noqa: N818  (a stop signal, not an error)
	"""This part of the crawl has used its requests."""


class Crawler:
	"""Collects possible trap positions for both sides."""

	def __init__(self, explorer: Explorer, catalog: Catalog, max_requests: int) -> None:
		self._explorer = explorer
		self._catalog = catalog
		self._left = max_requests
		self._reserve = 0
		self._stats: dict[str, PositionStats] = {}
		self.found: dict[tuple[str, chess.Color], TrapPosition] = {}
		self.average = {chess.WHITE: 0.5, chess.BLACK: 0.5}

	def run(self, progress: Callable[[str], None] = lambda _: None) -> list[TrapPosition]:
		"""Collect until the request limit; returns every position with uneven results."""
		explore = int(self._left * EXPLORE_SHARE)
		white = average_score(self._moves(()))
		self.average = {chess.WHITE: white, chess.BLACK: 1 - white}
		self._limited(self._follow_named, reserve=explore)
		progress(f"named lines done, {self._left} requests left")
		self._limited(lambda: self._explore(chess.WHITE), reserve=self._left // 2)
		progress(f"explored for white, {self._left} requests left")
		self._limited(lambda: self._explore(chess.BLACK), reserve=0)
		progress(f"explored for black, {self._left} requests left")
		return [position for position in self.found.values() if self.is_uneven(position)]

	def run_course(self, course: Course) -> list[TrapPosition]:
		"""Collect traps the opponent can set after a course's first moves."""
		against = SIDE_COLORS[course.file.side]
		white = average_score(self._moves(()))
		self.average = {chess.WHITE: white, chess.BLACK: 1 - white}
		entry = tuple(move.move.uci() for move in course.entry_moves)
		self._limited(
			lambda: self._explore(not against, entry, len(entry) + COURSE_SEARCH_PLIES), reserve=0
		)
		return [position for position in self.found.values() if self.is_uneven(position)]

	def _limited(self, part: Callable[[], None], reserve: int) -> None:
		"""Run one part of the crawl until it is done or only `reserve` requests are left."""
		self._reserve = reserve
		with suppress(RequestLimitReached):
			part()

	def _follow_named(self) -> None:
		"""Record the positions along the named lines, the most played ones first.

		How often a move was played is known from the position before it, so rarely played
		lines cost no request.
		"""
		following: dict[tuple[str, ...], set[str]] = {}
		for path in self.named_paths():
			for index, uci in enumerate(path):
				following.setdefault(path[:index], set()).add(uci)
		both = {chess.WHITE: True, chess.BLACK: True}
		start = _NamedStep((), {chess.WHITE: 1.0, chess.BLACK: 1.0}, both)
		order = itertools.count()
		queue = [(0, next(order), start)]
		while queue:
			_, _, step = heapq.heappop(queue)
			moves = step.moves
			mover = chess.WHITE if len(moves) % 2 == 0 else chess.BLACK
			if moves:
				setter = not mover
				self._record(moves, setter, step.reach[setter], step.in_courses[setter])
			stats = self._moves(moves)
			course_moves = self._course_moves(mover, moves)
			for stat in stats:
				if stat.uci not in following.get(moves, ()) or stat.games < MIN_GAMES:
					continue
				# The mover answers the other side's traps here.
				reach = {**step.reach}
				reach[not mover] *= _share(stats, stat.uci)
				in_courses = {**step.in_courses}
				in_courses[not mover] &= stat.uci in course_moves
				after = _NamedStep((*moves, stat.uci), reach, in_courses)
				heapq.heappush(queue, (-stat.games, next(order), after))

	def named_paths(self) -> list[tuple[str, ...]]:
		"""Move sequences of the sharp openings in the table, without those that are part of
		another one."""
		paths = {
			tuple(uci for uci in line[:MAX_PLY])
			for name, line in self._catalog.opening_names.lines()
			if TRAPPY_NAME.search(name)
		}
		prefixes = {path[:length] for path in paths for length in range(1, len(path))}
		return sorted(paths - prefixes)

	def is_uneven(self, position: TrapPosition) -> bool:
		"""Whether results favour the setter clearly, here or after a popular reply."""
		if position.games < MIN_GAMES:
			return False
		average = self.average[position.setter]
		return position.score_gain >= MIN_SCORE_GAIN or any(
			reply.games / position.games >= MIN_REPLY_SHARE
			and score_for(position.setter, reply.white_score()) - average >= MIN_REPLY_GAIN
			for reply in position.replies
		)

	# --- helpers ---------------------------------------------------------------------------

	def _moves(self, moves: tuple[str, ...]) -> tuple[MoveStat, ...]:
		return self._position(moves).moves

	def _position(self, moves: tuple[str, ...]) -> PositionStats:
		key = position_key(_board(moves))
		if key not in self._stats:
			if not self._explorer.is_cached(moves):
				if self._left <= self._reserve:
					raise RequestLimitReached
				self._left -= 1
			self._stats[key] = self._explorer.beginner_stats(moves)
		return self._stats[key]

	def _course_moves(self, side: chess.Color, moves: Sequence[str]) -> set[str]:
		"""What the user's courses for `side` play in this position."""
		key = position_key(_board(moves))
		return {
			edge.uci
			for course in self._catalog.courses.values()
			if course.file.side == COLOR_NAMES[side]
			if (node := course.graph.node(key)) is not None
			for edge in node.edges.values()
		}

	def _record(
		self, moves: tuple[str, ...], setter: chess.Color, reach: float, in_courses: bool
	) -> TrapPosition:
		stats = self._position(moves)
		gain = score_for(setter, average_score(stats.moves)) - self.average[setter]
		position = TrapPosition(moves, setter, reach, in_courses, gain, stats.games, stats.moves)
		key = (position_key(_board(moves)), setter)
		known = self.found.get(key)
		if known is None or (in_courses, reach) > (known.in_courses, known.reach):
			self.found[key] = position
		return position

	def _explore(
		self, setter: chess.Color, start: tuple[str, ...] = (), max_ply: int = MAX_PLY
	) -> None:
		"""Best first from a position."""
		order = itertools.count()
		# (negative priority, tie-break, moves, reach, in_courses), always the setter to move.
		queue: list[tuple[float, int, tuple[str, ...], float, bool]] = []
		setter_moves = (len(start) % 2 == 0) == (setter == chess.WHITE)
		first = [(start, 1.0, True)] if setter_moves else self._answers(start, setter, 1.0, True)
		for step in first:
			heapq.heappush(queue, (0.0, next(order), *step))
		while queue:
			_, _, moves, reach, in_courses = heapq.heappop(queue)
			for trap_move in self._trap_moves(moves):
				path = (*moves, trap_move)
				position = self._record(path, setter, reach, in_courses)
				if position.games < MIN_GAMES or len(path) + 2 > max_ply:
					continue
				for after, new_reach, follows in self._answers(path, setter, reach, in_courses):
					priority = new_reach * 2 ** (RESULT_WEIGHT * position.score_gain)
					heapq.heappush(queue, (-priority, next(order), after, new_reach, follows))

	def _trap_moves(self, moves: tuple[str, ...]) -> list[str]:
		stats = self._moves(moves)
		games = sum(stat.games for stat in stats)
		return [
			stat.uci
			for stat in stats[:TRAP_MOVES_PER_POSITION]
			if stat.games >= MIN_GAMES and stat.games / games >= MIN_TRAP_MOVE_SHARE
		]

	def _answers(
		self, moves: tuple[str, ...], setter: chess.Color, reach: float, in_courses: bool
	) -> Iterator[tuple[tuple[str, ...], float, bool]]:
		"""The positions after each popular reply and after every reply of the courses."""
		stats = self._moves(moves)
		games = sum(stat.games for stat in stats)
		course_moves = self._course_moves(not setter, moves) if in_courses else set()
		for stat in stats:
			share = stat.games / games
			follows = stat.uci in course_moves
			if follows or (share >= MIN_REPLY_SHARE and reach * share >= MIN_REACH):
				yield (*moves, stat.uci), reach * share, follows


def _share(stats: Sequence[MoveStat], uci: str) -> float:
	games = sum(stat.games for stat in stats)
	return next((stat.games / games for stat in stats if stat.uci == uci), 0.0)


def check_position(
	position: TrapPosition, evaluator: Evaluator, catalog: Catalog
) -> TrapCandidate | None:
	"""Ask the engine about a position; None unless it is a trap."""
	measured = measure_position(position, evaluator, catalog)
	return measured if measured is not None and measured.is_trap else None


def line_position(explorer: Explorer, moves: Sequence[str]) -> TrapPosition:
	"""The position after a line the author chose, with what players below 1200 reply."""
	setter = chess.WHITE if len(moves) % 2 else chess.BLACK
	stats = explorer.beginner_stats(moves)
	return TrapPosition(tuple(moves), setter, 0.0, False, 0.0, stats.games, stats.moves)


def measure_position(
	position: TrapPosition, evaluator: Evaluator, catalog: Catalog
) -> TrapCandidate | None:
	"""What the trap move and every popular reply cost; None if the engine cannot say."""
	board = _board(position.moves)
	if board.is_game_over():
		return None
	sign = 1 if board.turn == chess.WHITE else -1
	here = evaluator.evaluate(board)
	before = board.copy()
	before.pop()
	cost = sign * (here.score_cp - evaluator.evaluate(before).score_cp)
	if not here.complete or here.best_move is None:
		return None
	checked = []
	for reply in position.replies:
		share = reply.games / position.games
		if share < MIN_CHECKED_SHARE:
			continue
		after = board.copy()
		after.push_uci(reply.uci)
		if after.is_game_over():
			continue
		result = evaluator.evaluate(after)
		loss = max(0, sign * (here.score_cp - result.score_cp))
		score = score_for(position.setter, reply.white_score())
		checked.append(CheckedReply(reply.san, reply.uci, share, loss, score))
	return TrapCandidate(
		position=position,
		sans=_sans(position.moves),
		name=_last_name(position.moves, catalog),
		cost_cp=max(0, cost),
		replies=tuple(checked),
		best_reply=board.san(here.best_move),
	)


def _sans(moves: Sequence[str]) -> tuple[str, ...]:
	board = chess.Board()
	sans = []
	for uci in moves:
		sans.append(board.san(chess.Move.from_uci(uci)))
		board.push_uci(uci)
	return tuple(sans)


def _last_name(moves: Sequence[str], catalog: Catalog) -> str | None:
	"""The last named position on the way."""
	board = chess.Board()
	name = None
	for uci in moves:
		board.push_uci(uci)
		named = catalog.opening_names.named_at(position_key(board))
		name = named[0].label if named else name
	return name
