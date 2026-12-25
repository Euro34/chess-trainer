"""A random opening game: replaying it, and what theory and the engine say about its moves.

The API is stateless. Every random choice comes from the game's seed and the ply, and whether
anyone has left the courses, or a trap was set, is worked out by replaying the moves.
"""

import random
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Protocol

import chess

from app.chess_core.analysis import MoveAssessor
from app.chess_core.engine import EngineLine, PositionEvaluation, TopLines
from app.chess_core.positions import position_key

from .content.catalog import Catalog
from .content.graph import GraphNode
from .content.opening_names import belongs_to
from .content.schema import ListedMistake
from .content.traps import Trap
from .content.validator import Course
from .play_schemas import (
	BlockedReplies,
	CourseRef,
	PlayMode,
	PlayPosition,
	SurpriseFrequency,
	TheoryMove,
)
from .presenters import ContentPresenter
from .schemas import MoveOut, OpeningRef, Side
from .verdicts import (
	SIDE_COLORS,
	VerdictBuilder,
	find_known_mistake,
	move_out,
	parse_uci_move,
	side_to_move,
)


class PlayAnalyzer(MoveAssessor, Protocol):
	"""The engine as the player needs it: judging moves, evaluating and listing moves."""

	def evaluate(self, board: chess.Board) -> PositionEvaluation | None: ...

	def top_lines(self, board: chess.Board, count: int) -> TopLines | None: ...


@dataclass(frozen=True)
class PlayRules:
	"""The limits of a game (configuration `PLAY_*` and `JUDGE_PLAYABLE_LOSS_CP`)."""

	playable_loss_cp: int
	inaccuracy_loss_cp: int
	surprise_latest_turn: int
	trap_share: float
	blunder_min_loss_cp: int
	blunder_max_loss_cp: int
	engine_candidates: int
	followup_moves: int
	equal_cp: int
	clear_cp: int
	band_tolerance_cp: int
	# Losing this much of the winning chances in total makes a rated game worth nothing.
	zero_score_loss: float


@dataclass(frozen=True)
class Game:
	"""A replayed game."""

	side: Side
	mode: PlayMode
	seed: int
	surprise: SurpriseFrequency
	blocked: BlockedReplies
	board: chess.Board
	# The move that left the courses, None while in them.
	left_ply: int | None = None
	# The bot's move that no course, trap or table plays: a blunder (or a last resort).
	blunder_ply: int | None = None
	# The trap the bot has set, and the move that set it.
	trap: Trap | None = None
	trap_ply: int | None = None

	@property
	def key(self) -> str:
		"""The position on the board."""
		return position_key(self.board)

	@property
	def user_to_move(self) -> bool:
		"""Whether it is the user's turn."""
		return self.board.turn == SIDE_COLORS[self.side]

	@property
	def followups(self) -> int:
		"""How many moves the user has played since the courses were left or a trap was set."""
		since = max(self.left_ply or 0, self.trap_ply or 0)
		user_parity = 1 if self.side == "white" else 0
		return sum(ply % 2 == user_parity for ply in range(since + 1, self.board.ply() + 1))

	def rng(self, purpose: str) -> random.Random:
		"""Random choices for one purpose at this point of the game, the same every time."""
		return random.Random(f"{self.seed}:{self.board.ply()}:{purpose}")

	def seeded(self, purpose: str) -> random.Random:
		"""Random choices for the whole game, the same at every ply."""
		return random.Random(f"{self.seed}:{purpose}")


class PlayTheory:
	"""What the courses, the opening table and the listed traps know about positions."""

	def __init__(self, catalog: Catalog, verdicts: VerdictBuilder) -> None:
		self.catalog = catalog
		self._verdicts = verdicts

	# --- the game --------------------------------------------------------------------------

	def replay(self, request: PlayPosition) -> Game:
		"""Replay the moves and work out who left the courses, and when."""
		game = Game(
			request.side,
			request.mode,
			request.seed,
			request.surprise,
			request.blocked,
			chess.Board(),
		)
		for index, uci in enumerate(request.moves):
			game = self.step(game, parse_uci_move(game.board, uci, index + 1))
		return game

	def step(self, game: Game, move: chess.Move) -> Game:
		"""The game after one more move.

		A transposition leads back into the courses, except after a blunder, so that the
		promised number of answers to it follows.
		"""
		board = game.board.copy()
		board.push(move)
		moved = replace(game, board=board)
		if not game.user_to_move:
			trap = self.catalog.traps.set_at(game.side, moved.key)
			if trap is not None:
				moved = replace(moved, trap=trap, trap_ply=board.ply())
		if game.blunder_ply is not None:
			return moved
		if self.book(game.side, moved.key):
			return replace(moved, left_ply=None)
		if not game.user_to_move and not self._is_known(game, move, moved.key):
			moved = replace(moved, blunder_ply=board.ply())
		return moved if game.left_ply else replace(moved, left_ply=board.ply())

	def _is_known(self, game: Game, move: chess.Move, key_after: str) -> bool:
		"""Whether a trap or the opening table explains the bot's move.

		Once the courses are left, the bot also plays the engine's best moves; only its first
		own move is a surprise.
		"""
		return (
			game.left_ply is not None
			or self.catalog.opening_names.through(key_after) is not None
			or any(m == move for _, m in self.catalog.traps.next_moves(game.side, game.key))
		)

	# --- the courses -----------------------------------------------------------------------

	def book(self, side: Side | None, key: str) -> list[tuple[Course, GraphNode]]:
		"""The courses for this side (None: for both) that reach a position, in a stable order."""
		found = []
		for course_id in sorted(self.catalog.courses):
			course = self.catalog.courses[course_id]
			node = course.graph.node(key) if side in (None, course.file.side) else None
			if node is not None:
				found.append((course, node))
		return found

	def book_moves(self, game: Game) -> list[MoveOut]:
		"""Every course move here."""
		moves = {
			edge.uci: MoveOut(uci=edge.uci, san=edge.san)
			for _, node in self.book(game.side, game.key)
			for edge in node.edges.values()
		}
		return list(moves.values())

	def courses_playing(self, side: Side | None, key: str, uci: str) -> list[CourseRef]:
		"""The courses for this side (None: for both) that play a move here."""
		return [
			CourseRef(id=course.file.id, name=course.file.name)
			for course, node in self.book(side, key)
			if uci in node.edges
		]

	# --- the opening table -----------------------------------------------------------------

	def table_moves(self, board: chess.Board) -> list[chess.Move]:
		"""The moves of listed openings from here; one entry per opening that plays it."""
		next_moves = self.catalog.opening_names.next_moves(position_key(board))
		return [chess.Move.from_uci(uci) for uci in next_moves]

	def theory_move(
		self, side: Side | None, board: chess.Board, move: chess.Move
	) -> TheoryMove | None:
		"""The move as theory: played by a course, or leading to a position the table knows."""
		after = board.copy()
		after.push(move)
		names = self.catalog.opening_names
		key_after = position_key(after)
		named = names.named_at(key_after)
		opening = named[0] if named else names.through(key_after)
		courses = self.courses_playing(side, position_key(board), move.uci())
		if not courses and opening is None:
			return None
		return TheoryMove(
			move=move_out(board, move), courses=courses, opening=opening.name if opening else None
		)

	def theory_moves(self, side: Side | None, board: chess.Board) -> list[TheoryMove]:
		"""Every theory move here: the courses' moves, then the table's most listed ones."""
		key = position_key(board)
		ucis = [uci for _, node in self.book(side, key) for uci in node.edges]
		listed = Counter(self.catalog.opening_names.next_moves(key))
		ucis += [uci for uci, _ in listed.most_common()]
		moves = [
			self.theory_move(side, board, chess.Move.from_uci(uci)) for uci in dict.fromkeys(ucis)
		]
		return [move for move in moves if move is not None]

	def opening_at(self, game: Game) -> OpeningRef | None:
		"""The name of the position on the board, with a course about it if there is one."""
		return self._verdicts.named_opening(game.key, game.side)

	def sound_moves(self, side: Side | None, board: chess.Board) -> list[TheoryMove]:
		"""The theory moves worth playing: the opening table also names openings that lose."""
		mover = side_to_move(board)
		return [
			known
			for known in self.theory_moves(side, board)
			if not self.listed_mistake(mover, board, chess.Move.from_uci(known.move.uci))
		]

	def opening_so_far(self, side: Side, board: chess.Board) -> OpeningRef | None:
		"""The last named position on the way to this one."""
		key = self._last_named_key(board)
		return self._verdicts.named_opening(key, side) if key else None

	def _last_named_key(self, board: chess.Board) -> str | None:
		replayed = chess.Board()
		latest = None
		for move in board.move_stack:
			replayed.push(move)
			key = position_key(replayed)
			if self.catalog.opening_names.named_at(key):
				latest = key
		return latest

	# --- mistakes and blocks ---------------------------------------------------------------

	def listed_mistake(
		self, side: Side, board: chess.Board, move: chess.Move
	) -> ListedMistake | None:
		"""A mistake listed for this position in a course for the side, or in a trap."""
		for course_id in sorted(self.catalog.courses):
			course = self.catalog.courses[course_id]
			if course.file.side != side:
				continue
			if (mistake := find_known_mistake(course, board, move)) is not None:
				return mistake
		trap = self.catalog.traps.set_at(side, position_key(board))
		san = board.san(move)
		return next((m for m in trap.file.mistakes if m.move == san), None) if trap else None

	def is_blocked(self, game: Game, move: chess.Move) -> bool:
		"""Whether the user has ruled out this move of the bot.

		A blocked opening keeps the bot from entering it. Once the game is in it, because the
		user went there, the bot plays on.
		"""
		blocked = game.blocked
		key = game.key
		if any(b.position_key == key and b.uci == move.uci() for b in blocked.moves):
			return True
		if not blocked.openings:
			return False
		names = self.catalog.opening_names
		after = game.board.copy()
		after.push(move)
		entered = [name.name for name in names.named_at(position_key(after))]
		current_key = self._last_named_key(game.board)
		current = [name.name for name in names.named_at(current_key)] if current_key else []
		return any(
			any(belongs_to(name, opening) for name in entered)
			and not any(belongs_to(name, opening) for name in current)
			for opening in blocked.openings
		)


def engine_losses(
	analyzer: PlayAnalyzer | None, board: chess.Board, count: int
) -> dict[chess.Move, int]:
	"""What each of the engine's candidate moves loses against its best one, best first."""
	top = analyzer.top_lines(board, count) if analyzer else None
	if top is None:
		return {}
	sign = 1 if board.turn == chess.WHITE else -1

	def score(line: EngineLine) -> int:
		return sign * line.score_cp

	best = max(score(line) for line in top.lines)
	losses = {line.moves[0]: best - score(line) for line in top.lines}
	return dict(sorted(losses.items(), key=lambda item: item[1]))


@dataclass(frozen=True)
class PlayContext:
	"""What the parts of the player share."""

	catalog: Catalog
	analyzer: PlayAnalyzer | None
	rules: PlayRules
	present: ContentPresenter
	verdicts: VerdictBuilder
	theory: PlayTheory


def create_context(
	catalog: Catalog,
	analyzer: PlayAnalyzer | None,
	engine_name: Callable[[], str | None],
	rules: PlayRules,
) -> PlayContext:
	"""Put the shared parts together."""
	present = ContentPresenter(catalog)
	verdicts = VerdictBuilder(catalog, present, analyzer, engine_name, rules.playable_loss_cp)
	return PlayContext(catalog, analyzer, rules, present, verdicts, PlayTheory(catalog, verdicts))
