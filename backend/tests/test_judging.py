"""Move judging: every result, the order of the checks, transpositions and request errors.

The test course (tests/content_tree.py) is for White:
  giuoco-piano (main): e4 e5 Nf3 Nc6 Bc4 Bc5 c3   note at ply 7, mistake 4.Bxf7+ (refutation Kxf7)
  two-knights (side):  e4 e5 Nf3 Nc6 Bc4 Nf6 d3
"""

import copy
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import chess
import pytest

from app.chess_core.engine import MoveAssessment
from app.core.errors import AppError
from app.modules.openings.content.catalog import load_catalog
from app.modules.openings.content.graph import LinePosition
from app.modules.openings.judging import LineChooser
from app.modules.openings.schemas import JudgeMoveRequest, TrainingMode, TrainingPosition
from app.modules.openings.service import OpeningsService
from tests.content_tree import AI, COURSE_ID, ContentTree, default_quiz

PLAYABLE_LOSS_CP = 50
SMALL_LOSS = 10
BIG_LOSS = 300
BEST_SCORE = 40

START: list[str] = []
AFTER_E5 = ["e2e4", "e7e5"]
AFTER_NC6 = [*AFTER_E5, "g1f3", "b8c6"]
AFTER_BC5 = [*AFTER_NC6, "f1c4", "f8c5"]


class FakeAssessor:
	"""Every move loses `default_loss`, except moves listed in `losses`; None if `available`
	is False (no engine, or a cut-off search)."""

	name: str | None = "FakeFish 1"

	def __init__(
		self,
		losses: dict[str, int] | None = None,
		default_loss: int = SMALL_LOSS,
		available: bool = True,
	) -> None:
		self.losses = losses or {}
		self.default_loss = default_loss
		self.available = available
		self.calls = 0

	def assess(self, board: chess.Board, move: chess.Move) -> MoveAssessment | None:
		self.calls += 1
		if not self.available:
			return None
		best = next(iter(board.legal_moves))
		after = board.copy()
		after.push(move)
		loss = self.losses.get(move.uci(), self.default_loss)
		return MoveAssessment(
			best_move=best,
			best_score_cp=BEST_SCORE,
			best_mate=None,
			move_score_cp=BEST_SCORE - loss,
			move_mate=None,
			depth=15,
			complete=True,
			reply=next(iter(after.legal_moves)),
		)


def side_line(line_id: str, moves: list[str], name: str, locator: str) -> dict[str, Any]:
	"""A side line of the test course whose moves are covered by one opening-table row."""
	return {
		"schema_version": 1,
		"id": line_id,
		"course_id": COURSE_ID,
		"name": name,
		"kind": "side",
		"parent_line_id": "giuoco-piano",
		"moves": moves,
		"move_sources": [
			{"id": "lichess-chess-openings", "locator": locator, "up_to_ply": len(moves)}
		],
		"summary": {
			"why_good": {"text": "Test.", "provenance": AI},
			"main_idea": {"text": "Test.", "provenance": AI},
		},
		"quiz": default_quiz(),
	}


RUY_ROW = ("C60", "Ruy Lopez", "1. e4 e5 2. Nf3 Nc6 3. Bb5")
RUY_LINE = side_line("ruy", ["e4", "e5", "Nf3", "Nc6", "Bb5"], "Ruy Lopez", "C60 Ruy Lopez")


type ServiceFactory = Callable[..., OpeningsService]


@pytest.fixture
def make_service(tmp_path: Path) -> ServiceFactory:
	"""Build a service from a content tree; `change` edits the tree before it is written."""
	counter = iter(range(1000))

	def build(
		change: Callable[[ContentTree], None] | None = None,
		assessor: FakeAssessor | None = None,
		choose_line: LineChooser | None = None,
	) -> OpeningsService:
		tree = ContentTree(tmp_path / f"content-{next(counter)}")
		if change:
			change(tree)
		result = load_catalog(tree.write())
		assert not result.errors, result.errors
		return OpeningsService(result.catalog, assessor, None, PLAYABLE_LOSS_CP, choose_line)

	return build


def judge_request(
	moves: list[str], move: str, line_id: str = "giuoco-piano", mode: TrainingMode = "practice"
) -> JudgeMoveRequest:
	return JudgeMoveRequest(course_id=COURSE_ID, line_id=line_id, mode=mode, moves=moves, move=move)


def with_ruy_line(tree: ContentTree) -> None:
	tree.tsv_rows.append(RUY_ROW)
	tree.add_line(RUY_LINE)


def with_ruy_name(tree: ContentTree) -> None:
	tree.tsv_rows.append(RUY_ROW)


# --- expected ------------------------------------------------------------------------------


def test_expected_move_gets_the_opponent_reply(make_service: ServiceFactory) -> None:
	answer = make_service().judge(judge_request(START, "e2e4"))
	assert answer.result == "expected"
	assert not answer.counts_as_mistake
	assert answer.move.san == "e4"
	assert answer.expected_move is None
	assert answer.progress is not None
	assert answer.progress.opponent_reply is not None
	assert answer.progress.opponent_reply.move.san == "e5"
	assert answer.progress.line_ply == 2
	assert not answer.progress.line_complete


def test_last_move_shows_its_note_and_completes_the_line(make_service: ServiceFactory) -> None:
	answer = make_service().judge(judge_request(AFTER_BC5, "c2c3"))
	assert answer.result == "expected"
	assert answer.note is not None
	assert answer.note.text == "Prepares d4."
	assert answer.note.provenance.origin == "sourced"
	assert answer.progress is not None
	assert answer.progress.line_complete
	assert answer.progress.opponent_reply is None


def test_line_ending_on_opponent_move_completes_after_the_reply(
	make_service: ServiceFactory,
) -> None:
	def end_on_black(tree: ContentTree) -> None:
		line = tree.line("giuoco-piano")
		line["moves"] = line["moves"][:6]
		line["move_sources"] = [line["move_sources"][0]]
		line["notes"] = []
		line["mistakes"] = []

	answer = make_service(end_on_black).judge(judge_request(AFTER_NC6, "f1c4"))
	assert answer.progress is not None
	assert answer.progress.opponent_reply is not None
	assert answer.progress.opponent_reply.move.san == "Bc5"
	assert answer.progress.line_complete


def test_a_transposed_move_order_is_accepted(make_service: ServiceFactory) -> None:
	# 1.Nf3 Nc6 2.e4 e5 reaches the line's position after 2...Nc6 by another order.
	transposed = ["g1f3", "b8c6", "e2e4", "e7e5"]
	answer = make_service().judge(judge_request(transposed, "f1c4"))
	assert answer.result == "expected"
	assert answer.progress is not None
	assert answer.progress.line_ply == 6
	assert answer.progress.opponent_reply is not None
	assert answer.progress.opponent_reply.move.san == "Bc5"


def test_a_move_reaching_a_later_position_resyncs(make_service: ServiceFactory) -> None:
	# The line wastes four moves; playing 1.e4 at once reaches its final position.
	shuffle = side_line(
		"shuffle", ["Nf3", "Nf6", "Ng1", "Ng8", "e4"], "Shuffle", "A00 Test Shuffle"
	)

	def add_shuffle(tree: ContentTree) -> None:
		tree.tsv_rows.append(("A00", "Test Shuffle", "1. Nf3 Nf6 2. Ng1 Ng8 3. e4"))
		tree.add_line(shuffle)

	answer = make_service(add_shuffle).judge(judge_request(START, "e2e4", line_id="shuffle"))
	assert answer.result == "expected"
	assert answer.resynced
	assert answer.note is None
	assert answer.progress is not None
	assert answer.progress.line_ply == 5
	assert answer.progress.line_complete


def test_candidate_lines_are_the_lines_through_the_position(make_service: ServiceFactory) -> None:
	answer = make_service().judge(judge_request(AFTER_NC6[:2], "g1f3"))
	assert answer.progress is not None
	assert answer.progress.candidate_line_ids == ["giuoco-piano", "two-knights"]


# --- side lines ----------------------------------------------------------------------------


def test_move_into_another_line_is_a_side_line(make_service: ServiceFactory) -> None:
	answer = make_service(with_ruy_line).judge(judge_request(AFTER_NC6, "f1b5"))
	assert answer.result == "side_line"
	assert not answer.counts_as_mistake
	assert answer.side_line is not None
	assert answer.side_line.id == "ruy"
	assert answer.expected_move is not None
	assert answer.expected_move.san == "Bc4"
	assert answer.continue_allowed
	# Continuing there: the response already says how the side line goes on.
	assert answer.progress is not None
	assert answer.progress.line_id == "ruy"
	assert answer.progress.line_complete


def test_side_line_in_review_offers_only_take_back(make_service: ServiceFactory) -> None:
	request = judge_request(AFTER_NC6, "f1b5", mode="review")
	answer = make_service(with_ruy_line).judge(request)
	assert answer.result == "side_line"
	assert not answer.continue_allowed
	assert answer.progress is None


def test_side_line_prefers_the_main_line(make_service: ServiceFactory) -> None:
	# From the Ruy line, 3.Bc4 reaches positions of both other lines; the main line wins.
	answer = make_service(with_ruy_line).judge(judge_request(AFTER_NC6, "f1c4", line_id="ruy"))
	assert answer.result == "side_line"
	assert answer.side_line is not None
	assert answer.side_line.id == "giuoco-piano"
	assert answer.progress is not None
	assert answer.progress.opponent_reply is not None
	assert answer.progress.opponent_reply.move.san == "Bc5"


# --- known mistakes ------------------------------------------------------------------------


def test_listed_mistake_returns_reason_and_refutation(make_service: ServiceFactory) -> None:
	answer = make_service().judge(judge_request(AFTER_BC5, "c4f7"))
	assert answer.result == "known_mistake"
	assert answer.counts_as_mistake
	assert answer.mistake is not None
	assert answer.mistake.title == "Too early"
	assert [move.san for move in answer.mistake.refutation] == ["Kxf7"]
	assert answer.expected_move is not None
	assert answer.expected_move.san == "c3"
	assert answer.progress is None


def test_listed_mistake_wins_over_a_named_opening(make_service: ServiceFactory) -> None:
	def name_the_mistake(tree: ContentTree) -> None:
		tree.tsv_rows.append(
			("C50", "Italian Game: Jerome Gambit", "1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. Bxf7+")
		)

	answer = make_service(name_the_mistake).judge(judge_request(AFTER_BC5, "c4f7"))
	assert answer.result == "known_mistake"


# --- other openings ------------------------------------------------------------------------


def test_named_position_is_another_opening(make_service: ServiceFactory) -> None:
	assessor = FakeAssessor()
	answer = make_service(with_ruy_name, assessor).judge(judge_request(AFTER_NC6, "f1b5"))
	assert answer.result == "other_opening"
	assert not answer.counts_as_mistake
	assert answer.other_opening is not None
	assert answer.other_opening.name == "Ruy Lopez"
	assert answer.other_opening.eco == "C60"
	# The evaluation where the opening is reached is always shown; this move is not costly.
	assert answer.engine is not None
	assert answer.engine.move_score_cp == BEST_SCORE - SMALL_LOSS
	assert not answer.engine.costly


def test_named_opening_without_engine_has_no_evaluation(make_service: ServiceFactory) -> None:
	answer = make_service(with_ruy_name).judge(judge_request(AFTER_NC6, "f1b5"))
	assert answer.result == "other_opening"
	assert answer.engine is None


def test_named_opening_that_loses_much_is_a_mistake(make_service: ServiceFactory) -> None:
	assessor = FakeAssessor({"f1b5": BIG_LOSS})
	answer = make_service(with_ruy_name, assessor).judge(judge_request(AFTER_NC6, "f1b5"))
	assert answer.result == "engine_mistake"
	assert answer.counts_as_mistake
	assert answer.other_opening is not None
	assert answer.other_opening.name == "Ruy Lopez"
	assert answer.engine is not None
	assert answer.engine.loss_cp == BIG_LOSS
	assert answer.engine.costly


def test_position_of_another_course_names_that_course(make_service: ServiceFactory) -> None:
	def add_ruy_course(tree: ContentTree) -> None:
		tree.tsv_rows.append(RUY_ROW)
		course = copy.deepcopy(tree.course)
		course.update(id="ruy-test", name="Ruy Lopez (test)", main_line_id="ruy")
		course["line_order"] = ["ruy"]
		line = copy.deepcopy(RUY_LINE)
		line.update(course_id="ruy-test", kind="main", parent_line_id=None)
		tree.other_courses.append((course, {"ruy": line}))

	answer = make_service(add_ruy_course).judge(judge_request(AFTER_NC6, "f1b5"))
	assert answer.result == "other_opening"
	assert answer.other_opening is not None
	assert answer.other_opening.course_id == "ruy-test"
	assert answer.other_opening.line_id == "ruy"
	assert answer.other_opening.name == "Ruy Lopez (test): Ruy Lopez"


# --- move order ----------------------------------------------------------------------------


def test_later_line_move_played_early_is_move_order(make_service: ServiceFactory) -> None:
	answer = make_service(assessor=FakeAssessor()).judge(judge_request(AFTER_E5, "f1c4"))
	assert answer.result == "move_order"
	assert not answer.counts_as_mistake
	assert answer.expected_move is not None
	assert answer.expected_move.san == "Nf3"
	assert answer.engine is not None


def test_move_order_without_engine_is_unknown(make_service: ServiceFactory) -> None:
	answer = make_service().judge(judge_request(AFTER_E5, "f1c4"))
	assert answer.result == "unknown"


BISHOPS_OPENING = ("C23", "Bishop's Opening", "1. e4 e5 2. Bc4")


def with_bishops_opening(tree: ContentTree) -> None:
	tree.tsv_rows.append(BISHOPS_OPENING)


def test_move_order_wins_over_a_named_opening(make_service: ServiceFactory) -> None:
	# 2.Bc4 is named in the table, but the course itself says more: it is a later line move.
	service = make_service(with_bishops_opening, FakeAssessor())
	answer = service.judge(judge_request(AFTER_E5, "f1c4"))
	assert answer.result == "move_order"


def test_without_engine_a_named_early_move_is_another_opening(
	make_service: ServiceFactory,
) -> None:
	answer = make_service(with_bishops_opening).judge(judge_request(AFTER_E5, "f1c4"))
	assert answer.result == "other_opening"
	assert answer.other_opening is not None
	assert answer.other_opening.name == "Bishop's Opening"


def test_costly_early_named_move_is_an_engine_mistake(
	make_service: ServiceFactory,
) -> None:
	assessor = FakeAssessor({"f1c4": BIG_LOSS})
	answer = make_service(with_bishops_opening, assessor).judge(judge_request(AFTER_E5, "f1c4"))
	assert answer.result == "engine_mistake"
	assert answer.other_opening is not None


def test_early_line_move_losing_much_is_an_engine_mistake(make_service: ServiceFactory) -> None:
	assessor = FakeAssessor({"f1c4": BIG_LOSS})
	answer = make_service(assessor=assessor).judge(judge_request(AFTER_E5, "f1c4"))
	assert answer.result == "engine_mistake"
	assert answer.counts_as_mistake


# --- engine results ------------------------------------------------------------------------


def test_small_loss_outside_the_course_is_playable(make_service: ServiceFactory) -> None:
	answer = make_service(assessor=FakeAssessor()).judge(judge_request(AFTER_E5, "d2d4"))
	assert answer.result == "playable"
	assert not answer.counts_as_mistake
	assert answer.expected_move is not None
	assert answer.expected_move.san == "Nf3"
	assert answer.engine is not None
	assert answer.engine.engine_name == "FakeFish 1"


def test_loss_at_the_limit_is_still_playable(make_service: ServiceFactory) -> None:
	assessor = FakeAssessor({"d2d4": PLAYABLE_LOSS_CP})
	answer = make_service(assessor=assessor).judge(judge_request(AFTER_E5, "d2d4"))
	assert answer.result == "playable"


def test_big_loss_is_an_engine_mistake_with_a_reply(make_service: ServiceFactory) -> None:
	assessor = FakeAssessor({"d1h5": PLAYABLE_LOSS_CP + 1})
	answer = make_service(assessor=assessor).judge(judge_request(AFTER_E5, "d1h5"))
	assert answer.result == "engine_mistake"
	assert answer.counts_as_mistake
	assert answer.engine is not None
	assert answer.engine.loss_cp == PLAYABLE_LOSS_CP + 1
	assert answer.engine.reply is not None


def test_without_engine_the_move_is_unknown(make_service: ServiceFactory) -> None:
	answer = make_service().judge(judge_request(AFTER_E5, "d2d4"))
	assert answer.result == "unknown"
	assert not answer.counts_as_mistake
	assert answer.engine is None


def test_cut_off_search_counts_as_unknown(make_service: ServiceFactory) -> None:
	assessor = FakeAssessor(available=False)
	answer = make_service(assessor=assessor).judge(judge_request(AFTER_E5, "d2d4"))
	assert answer.result == "unknown"


def test_course_moves_never_ask_the_engine(make_service: ServiceFactory) -> None:
	assessor = FakeAssessor()
	service = make_service(with_ruy_line, assessor)
	service.judge(judge_request(START, "e2e4"))
	service.judge(judge_request(AFTER_NC6, "f1b5"))
	service.judge(judge_request(AFTER_BC5, "c4f7"))
	assert assessor.calls == 0


def test_engine_is_asked_once_per_request(make_service: ServiceFactory) -> None:
	assessor = FakeAssessor({"f1c4": BIG_LOSS})
	make_service(assessor=assessor).judge(judge_request(AFTER_E5, "f1c4"))
	assert assessor.calls == 1


# --- opponent moves and the black side -----------------------------------------------------


def make_black(tree: ContentTree) -> None:
	tree.course["side"] = "black"
	tree.line("giuoco-piano")["mistakes"] = []


def test_opponent_plays_first_for_a_black_course(make_service: ServiceFactory) -> None:
	service = make_service(make_black)
	request = TrainingPosition(course_id=COURSE_ID, line_id="giuoco-piano", mode="learn", moves=[])
	answer = service.opponent_move(request)
	assert answer.opponent_reply is not None
	assert answer.opponent_reply.move.san == "e4"
	assert answer.line_ply == 1


def test_black_judging_works_after_the_first_move(make_service: ServiceFactory) -> None:
	answer = make_service(make_black).judge(judge_request(["e2e4"], "e7e5"))
	assert answer.result == "expected"
	assert answer.progress is not None
	assert answer.progress.opponent_reply is not None
	assert answer.progress.opponent_reply.move.san == "Nf3"


# --- request errors ------------------------------------------------------------------------


def error_code(service: OpeningsService, request: JudgeMoveRequest) -> tuple[int, str]:
	with pytest.raises(AppError) as raised:
		service.judge(request)
	return raised.value.status_code, raised.value.code


def test_unknown_course_and_line(make_service: ServiceFactory) -> None:
	service = make_service()
	request = judge_request(START, "e2e4")
	assert error_code(service, request.model_copy(update={"course_id": "nope"})) == (
		404,
		"course_not_found",
	)
	assert error_code(service, judge_request(START, "e2e4", line_id="nope")) == (
		404,
		"line_not_found",
	)


def test_illegal_moves_are_rejected_with_their_ply(make_service: ServiceFactory) -> None:
	service = make_service()
	with pytest.raises(AppError) as raised:
		service.judge(judge_request(["e2e4", "e2e4"], "g1f3"))
	assert raised.value.code == "illegal_move"
	assert raised.value.details == {"ply": 2, "move": "e2e4"}
	assert error_code(service, judge_request(START, "e2e5")) == (422, "illegal_move")


def test_moves_off_the_line_are_rejected(make_service: ServiceFactory) -> None:
	assert error_code(make_service(), judge_request(["d2d4", "d7d5"], "c2c4")) == (
		409,
		"position_not_in_line",
	)


def test_judging_the_opponent_turn_is_rejected(make_service: ServiceFactory) -> None:
	assert error_code(make_service(), judge_request(["e2e4"], "e7e5")) == (409, "wrong_turn")


def test_finished_line_is_rejected(make_service: ServiceFactory) -> None:
	finished = [*AFTER_BC5, "c2c3"]
	# After 4.c3 it is Black's turn and the line is over.
	assert error_code(make_service(), judge_request(finished, "g8f6")) == (409, "line_finished")


# --- mixed practice ------------------------------------------------------------------------


class RecordingChooser:
	"""Picks the option at `index` (clamped) and remembers what it was offered."""

	def __init__(self, index: int = -1) -> None:
		self.index = index
		self.offered: list[list[str]] = []

	def __call__(self, options: Sequence[LinePosition]) -> LinePosition:
		self.offered.append([option.line_id for option in options])
		return options[max(-len(options), min(self.index, len(options) - 1))]


def test_mixed_opponent_chooses_among_the_lines_through_the_position(
	make_service: ServiceFactory,
) -> None:
	chooser = RecordingChooser(index=-1)
	answer = make_service(choose_line=chooser).judge(judge_request(AFTER_NC6, "f1c4", mode="mixed"))

	assert answer.result == "expected"
	# Main line first, then line_order; the chooser took the last one.
	assert chooser.offered == [["giuoco-piano", "two-knights"]]
	assert answer.progress is not None
	assert answer.progress.line_id == "two-knights"
	assert answer.progress.opponent_reply is not None
	assert answer.progress.opponent_reply.move.san == "Nf6"
	assert answer.progress.candidate_line_ids == ["two-knights"]


def test_mixed_follows_the_chosen_line_on_the_next_request(make_service: ServiceFactory) -> None:
	service = make_service(choose_line=RecordingChooser(index=-1))
	answer = service.judge(
		judge_request([*AFTER_NC6, "f1c4", "g8f6"], "d2d3", line_id="two-knights", mode="mixed")
	)
	assert answer.result == "expected"
	assert answer.progress is not None
	assert answer.progress.line_complete


def test_mixed_accepts_a_move_into_another_line(make_service: ServiceFactory) -> None:
	chooser = RecordingChooser()
	service = make_service(with_ruy_line, choose_line=chooser)

	mixed = service.judge(judge_request(AFTER_NC6, "f1b5", mode="mixed"))
	assert mixed.result == "expected"
	assert not mixed.counts_as_mistake
	assert mixed.progress is not None
	assert mixed.progress.line_id == "ruy"
	# The Ruy Lopez line ends here, and an ended line can be chosen, so it can be completed.
	assert chooser.offered == [["ruy"]]
	assert mixed.progress.line_complete
	assert mixed.progress.opponent_reply is None

	practice = service.judge(judge_request(AFTER_NC6, "f1b5", mode="practice"))
	assert practice.result == "side_line"


def test_mixed_still_explains_known_mistakes(make_service: ServiceFactory) -> None:
	answer = make_service(choose_line=RecordingChooser()).judge(
		judge_request([*AFTER_NC6, "f1c4", "f8c5"], "c4f7", mode="mixed")
	)
	assert answer.result == "known_mistake"
	assert answer.counts_as_mistake
