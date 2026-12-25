"""Shared by the tests of the random opening player: a fake engine, courses and requests.

White courses: the test course (Italian, two lines) and a one-line Queen's Gambit.
"""

import copy
from collections.abc import Callable

import chess
import pytest

from app.chess_core.engine import EngineLine, MoveAssessment, PositionEvaluation, TopLines
from app.chess_core.positions import position_key
from app.core.errors import AppError
from app.modules.openings.content.catalog import Catalog
from app.modules.openings.play import OpeningPlayer
from app.modules.openings.play_game import PlayContext, PlayRules, create_context
from app.modules.openings.play_schemas import PlayHintRequest, PlayMoveResponse
from tests.content_tree import AI, ContentTree

RULES = PlayRules(
	playable_loss_cp=50,
	inaccuracy_loss_cp=25,
	surprise_latest_turn=2,
	# Without traps every surprise is a blunder; the trap tests change this.
	trap_share=0,
	blunder_min_loss_cp=100,
	blunder_max_loss_cp=300,
	engine_candidates=30,
	followup_moves=3,
	equal_cp=30,
	clear_cp=100,
	band_tolerance_cp=15,
	zero_score_loss=0.3,
)
AFTER_BC5 = ["e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5"]
ITALIAN = [*AFTER_BC5, "c2c3"]
PLANS = ["Prepare d4.", "Trade queens.", "Push the h-pawn."]
QUIZ = {
	"advantages": {
		"correct": ["centre-control", "space"],
		"arguable": ["development"],
		"why": {"text": "c3 prepares d4.", "provenance": AI},
	},
	"plan": {
		"correct": PLANS[0],
		"wrong": PLANS[1:],
		"why": {"text": "White wants a centre.", "provenance": AI},
	},
}


class FakeEngine:
	"""Moves lose what `losses` says (default 10 cp); positions are worth `score` for White.

	`by_order` makes a judged move lose what `top_lines` says: 20 cp per place in the list.
	"""

	name: str | None = "FakeFish 1"

	def __init__(
		self,
		losses: dict[str, int] | None = None,
		score: int = 40,
		available: bool = True,
		by_order: bool = False,
	) -> None:
		self.by_order = by_order
		self.losses = losses or {}
		self.score = score
		self.available = available

	def assess(self, board: chess.Board, move: chess.Move) -> MoveAssessment | None:
		if not self.available:
			return None
		usual = 20 * list(board.legal_moves).index(move) if self.by_order else 10
		loss = self.losses.get(move.uci(), usual)
		return MoveAssessment(
			best_move=next(iter(board.legal_moves)),
			best_score_cp=40,
			best_mate=None,
			move_score_cp=40 - loss,
			move_mate=None,
			depth=15,
			complete=True,
		)

	def evaluate(self, board: chess.Board) -> PositionEvaluation | None:
		if not self.available:
			return None
		best = next(iter(board.legal_moves))
		return PositionEvaluation(self.score, None, 15, best, True)

	def top_lines(self, board: chess.Board, count: int) -> TopLines | None:
		"""Every move, the first one best, each next one 20 cp worse for the side to move."""
		if not self.available:
			return None
		sign = 1 if board.turn == chess.WHITE else -1
		moves = list(board.legal_moves)[:count]
		lines = tuple(EngineLine(-sign * 20 * i, None, (move,)) for i, move in enumerate(moves))
		return TopLines(lines, 15, True)


def two_courses(tree: ContentTree) -> None:
	"""Add a second White course with a single line, 1.d4 d5 2.c4."""
	tree.tsv_rows.append(("D06", "Queen's Gambit", "1. d4 d5 2. c4"))
	course = copy.deepcopy(tree.course)
	course.update(id="gambit-test", name="Gambit (test)", main_line_id="gambit")
	course["line_order"] = ["gambit"]
	line = copy.deepcopy(tree.line("giuoco-piano"))
	line.update(
		id="gambit",
		course_id="gambit-test",
		name="Queen's Gambit",
		moves=["d4", "d5", "c4"],
		notes=[],
		mistakes=[],
		move_sources=[
			{"id": "lichess-chess-openings", "locator": "D06 Queen's Gambit", "up_to_ply": 3}
		],
	)
	tree.other_courses.append((course, {"gambit": line}))
	tree.line("giuoco-piano")["quiz"] = QUIZ


def black_courses(tree: ContentTree) -> None:
	"""The same two courses, trained as Black. Their lines end on White's move."""
	two_courses(tree)
	tree.line("giuoco-piano")["mistakes"] = []
	tree.course["side"] = "black"
	tree.other_courses[0][0]["side"] = "black"


def player(
	catalog: Catalog, engine: FakeEngine | None = None, rules: PlayRules = RULES
) -> OpeningPlayer:
	return OpeningPlayer(context(catalog, engine, rules))


def context(
	catalog: Catalog, engine: FakeEngine | None = None, rules: PlayRules = RULES
) -> PlayContext:
	return create_context(catalog, engine, lambda: "FakeFish 1", rules)


def reply_of(answer: PlayMoveResponse) -> str | None:
	assert answer.progress is not None
	reply = answer.progress.opponent_reply
	return reply.uci if reply else None


def assert_conflict(call: Callable[[], object], code: str) -> None:
	with pytest.raises(AppError) as raised:
		call()
	assert (raised.value.status_code, raised.value.code) == (409, code)


# 2...a6 is not in the repertoire: the bot has left it.
OFF_BOOK = [*AFTER_BC5[:3], "a7a6"]


ENGLISH = [
	("A10", "English Opening", "1. c4"),
	("A20", "English Opening: King's English", "1. c4 e5"),
	("A25", "English Opening: Closed", "1. c4 e5 2. Nc3 Nc6 3. g3 g6 4. Bg2 Bg7"),
	("B22", "Sicilian Defense: Alapin Variation", "1. e4 c5 2. c3"),
]


def with_english(tree: ContentTree) -> None:
	two_courses(tree)
	tree.tsv_rows.extend(ENGLISH)


def hint_request(moves: list[str], source: str) -> PlayHintRequest:
	return PlayHintRequest.model_validate(
		{"side": "white", "seed": 1, "moves": moves, "source": source}
	)


def key_after(moves: list[str]) -> str:
	board = chess.Board()
	for uci in moves:
		board.push_uci(uci)
	return position_key(board)
