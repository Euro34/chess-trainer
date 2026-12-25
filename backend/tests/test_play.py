"""The random opening player: the repertoire over several courses, surprises and grading.

White courses: the test course (Italian, two lines) and a one-line Queen's Gambit.
"""

from dataclasses import replace
from typing import Any

import chess
import pytest

from app.chess_core.positions import position_key
from app.modules.openings.content.catalog import Catalog
from app.modules.openings.content.schema import Advantage
from app.modules.openings.play_questions import accepted_bands, evaluation_band
from app.modules.openings.play_schemas import (
	EvaluationBand,
	PlayGradeRequest,
	PlayMoveRequest,
	PlayPosition,
	SurpriseFrequency,
)
from app.modules.openings.schemas import Side
from tests.conftest import CatalogFactory, ClientFactory
from tests.content_tree import ContentTree
from tests.play_helpers import (
	AFTER_BC5,
	ITALIAN,
	OFF_BOOK,
	PLANS,
	RULES,
	FakeEngine,
	assert_conflict,
	black_courses,
	hint_request,
	player,
	reply_of,
	two_courses,
	with_english,
)


@pytest.fixture
def catalog(make_catalog: CatalogFactory) -> Catalog:
	return make_catalog(two_courses)


def request(
	moves: list[str], move: str, seed: int = 1, surprise: SurpriseFrequency = "never"
) -> PlayMoveRequest:
	return PlayMoveRequest(side="white", seed=seed, surprise=surprise, moves=moves, move=move)


# --- in the repertoire ---------------------------------------------------------------------


@pytest.mark.parametrize(("move", "reply"), [("e2e4", "e7e5"), ("d2d4", "d7d5")])
def test_a_move_of_any_course_is_accepted(catalog: Catalog, move: str, reply: str) -> None:
	answer = player(catalog).judge(request([], move))
	assert answer.result == "book"
	assert reply_of(answer) == reply


def test_the_last_move_finishes_the_line(catalog: Catalog) -> None:
	answer = player(catalog).judge(request(["d2d4", "d7d5"], "c2c4"))
	assert answer.progress is not None
	assert answer.progress.finished
	assert answer.progress.opponent_reply is None
	assert answer.progress.line is not None
	assert answer.progress.line.course_id == "gambit-test"
	assert answer.progress.line.line_id == "gambit"
	assert answer.progress.quiz is not None


def test_the_course_is_chosen_before_the_line(make_catalog: CatalogFactory) -> None:
	service = player(make_catalog(black_courses))
	first_moves = []
	for seed in range(400):
		reply = service.opponent_move(
			PlayPosition(side="black", seed=seed, surprise="never", moves=[])
		)
		assert reply.opponent_reply is not None
		first_moves.append(reply.opponent_reply.uci)
	# Two lines start with e4 and one with d4, but the two courses are equally likely.
	assert first_moves.count("e2e4") == pytest.approx(200, abs=40)
	assert set(first_moves) == {"e2e4", "d2d4"}


def test_the_same_seed_repeats_the_answer_and_seeds_differ(catalog: Catalog) -> None:
	service = player(catalog)
	replies = {
		seed: reply_of(service.judge(request(AFTER_BC5[:4], "f1c4", seed))) for seed in range(20)
	}
	assert set(replies.values()) == {"f8c5", "g8f6"}
	for seed, reply in replies.items():
		assert reply_of(service.judge(request(AFTER_BC5[:4], "f1c4", seed))) == reply


def test_a_cheap_move_outside_the_repertoire_is_simply_played(catalog: Catalog) -> None:
	answer = player(catalog, FakeEngine()).judge(request([], "a2a3"))
	assert answer.result == "playable"
	assert not answer.counts_as_mistake
	assert reply_of(answer) is not None
	# Told at the end of the game: what the repertoire plays instead.
	assert {move.san for move in answer.expected_moves} == {"e4", "d4"}


def test_a_costly_move_is_a_mistake(catalog: Catalog) -> None:
	answer = player(catalog, FakeEngine({"g2g4": 120})).judge(request([], "g2g4"))
	assert answer.result == "engine_mistake"
	assert answer.counts_as_mistake
	assert answer.progress is None


def test_a_listed_mistake_is_explained(catalog: Catalog) -> None:
	answer = player(catalog).judge(request(AFTER_BC5, "c4f7"))
	assert answer.result == "known_mistake"
	assert answer.mistake is not None
	assert answer.mistake.title == "Too early"


def test_a_move_of_the_opening_table_is_theory_whatever_the_engine_says(
	make_catalog: CatalogFactory,
) -> None:
	service = player(make_catalog(with_english), FakeEngine({"c2c4": 500}))
	answer = service.judge(request([], "c2c4"))
	assert answer.result == "theory"
	assert not answer.counts_as_mistake
	assert answer.progress is not None
	# The engine was not asked.
	assert answer.engine is None
	assert answer.other_opening is not None
	assert answer.other_opening.name == "English Opening"
	# The table knows the position, so another move order is theory too.
	other_order = service.judge(request(["c2c4", "b8c6", "b1c3", "e7e5"], "g2g3"))
	assert other_order.result == "theory"


def test_a_listed_mistake_is_a_mistake_although_the_table_names_it(
	make_catalog: CatalogFactory,
) -> None:
	def change(tree: ContentTree) -> None:
		two_courses(tree)
		tree.tsv_rows.append(
			("C54", "Italian Game: Jerome Gambit", "1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. Bxf7+")
		)

	answer = player(make_catalog(change)).judge(request(AFTER_BC5, "c4f7"))
	assert answer.result == "known_mistake"
	assert answer.progress is None


def test_without_the_engine_a_wrong_move_is_unknown(catalog: Catalog) -> None:
	answer = player(catalog).judge(request([], "a2a3"))
	assert answer.result == "unknown"
	assert answer.progress is None


def test_the_opening_is_named_as_far_as_the_game_has_come(catalog: Catalog) -> None:
	service = player(catalog)

	def name_after(moves: list[str], move: str) -> str | None:
		progress = service.judge(request(moves, move)).progress
		assert progress is not None
		return progress.opening.name if progress.opening else None

	assert name_after([], "e2e4") is None
	assert name_after(["d2d4", "d7d5"], "c2c4") == "Queen's Gambit"
	# 3...Bc5 and 4.c3 have names here; before them nothing gives the opening away.
	assert name_after(AFTER_BC5[:2], "g1f3") != name_after(AFTER_BC5, "c2c3")


# --- surprises -----------------------------------------------------------------------------


def test_the_bot_never_blunders_on_its_first_move(catalog: Catalog) -> None:
	service = player(catalog, FakeEngine(by_order=True))
	assert {reply_of(service.judge(request([], "e2e4", seed, "always"))) for seed in range(20)} == {
		"e7e5"
	}


def test_blunders_can_be_punished_and_stay_within_the_limits(catalog: Catalog) -> None:
	service = player(catalog, FakeEngine(by_order=True))
	board = chess.Board()
	for uci in AFTER_BC5[:3]:
		board.push_uci(uci)
	losses = {move.uci(): 20 * i for i, move in enumerate(board.legal_moves)}
	replies = {
		reply_of(service.judge(request(AFTER_BC5[:2], "g1f3", seed, "always")))
		for seed in range(60)
	}
	assert len(replies) > 3
	for reply in replies:
		assert reply is not None
		after = board.copy()
		after.push_uci(reply)
		key = position_key(after)
		assert all(course.graph.node(key) is None for course in catalog.courses.values())
		assert RULES.blunder_min_loss_cp <= losses[reply] <= RULES.blunder_max_loss_cp


def test_a_blunder_is_checked_alone_before_it_is_played(catalog: Catalog) -> None:
	# Every move looks worse than it is as long as all are searched at once.
	service = player(catalog, FakeEngine(by_order=False))
	answer = service.judge(request(AFTER_BC5[:2], "g1f3", surprise="always"))
	assert reply_of(answer) == "b8c6"


@pytest.mark.parametrize(
	("surprise", "expected"), [("never", 0), ("sometimes", 250), ("often", 500), ("always", 1000)]
)
def test_the_user_chooses_how_often_a_surprise_comes(
	catalog: Catalog, surprise: SurpriseFrequency, expected: int
) -> None:
	service = player(catalog, FakeEngine(by_order=True))
	replies = [
		reply_of(service.judge(request(AFTER_BC5[:2], "g1f3", seed, surprise)))
		for seed in range(1000)
	]
	left = sum(reply != "b8c6" for reply in replies)
	assert left == pytest.approx(expected, abs=0 if expected in {0, 1000} else 50)


@pytest.mark.parametrize("engine", [None, FakeEngine(available=False)])
def test_without_the_engine_there_is_no_surprise(
	catalog: Catalog, engine: FakeEngine | None
) -> None:
	answer = player(catalog, engine).judge(request(AFTER_BC5[:2], "g1f3", surprise="always"))
	assert reply_of(answer) == "b8c6"


def test_a_late_surprise_comes_at_the_last_chance_of_a_short_line(catalog: Catalog) -> None:
	rules = replace(RULES, surprise_latest_turn=50)
	service = player(catalog, FakeEngine(by_order=True), rules)
	replies = {
		reply_of(service.judge(request(AFTER_BC5[:4], "f1c4", s, "always"))) for s in range(20)
	}
	assert not replies & {"f8c5", "g8f6"}


def test_after_a_blunder_a_sound_move_is_accepted(catalog: Catalog) -> None:
	answer = player(catalog, FakeEngine()).judge(request(OFF_BOOK, "h2h3"))
	assert answer.result == "playable"
	assert not answer.in_repertoire
	assert reply_of(answer) is not None


def test_after_a_surprise_a_costly_move_is_taken_back(catalog: Catalog) -> None:
	answer = player(catalog, FakeEngine({"h2h3": 51})).judge(request(OFF_BOOK, "h2h3"))
	assert answer.result == "engine_mistake"
	assert answer.progress is None
	assert len(answer.expected_moves) == 1


def test_the_game_ends_after_three_answers(catalog: Catalog) -> None:
	service = player(catalog, FakeEngine())
	moves = list(OFF_BOOK)
	line = None
	for number in range(1, 4):
		board = chess.Board()
		for uci in moves:
			board.push_uci(uci)
		move = next(iter(board.legal_moves)).uci()
		answer = service.judge(request(moves, move))
		assert answer.progress is not None
		assert answer.progress.finished == (number == 3)
		line = answer.progress.line
		moves.append(move)
		if reply := reply_of(answer):
			moves.append(reply)
	assert line is None
	grade = service.grade(PlayGradeRequest(side="white", seed=1, moves=moves, evaluation="equal"))
	assert grade.evaluation is not None
	assert grade.advantages is None
	assert grade.plan is None


def test_an_engine_failure_after_a_surprise_ends_the_game(catalog: Catalog) -> None:
	answer = player(catalog, FakeEngine(available=False)).judge(request(OFF_BOOK, "h2h3"))
	assert answer.result == "unknown"
	assert not answer.counts_as_mistake
	assert answer.progress is not None
	assert answer.progress.finished


# --- keeping a move outside the repertoire -------------------------------------------------


def keep(moves: list[str], move: str) -> PlayMoveRequest:
	return request(moves, move).model_copy(update={"keep": True})


def test_the_bot_follows_the_opening_the_user_chose(
	make_catalog: CatalogFactory,
) -> None:
	# Without the engine the bot plays any listed move; here there is one at each step.
	service = player(make_catalog(with_english), None)
	first = service.judge(request([], "c2c4"))
	assert first.result == "theory"
	assert first.in_repertoire
	assert reply_of(first) == "e7e5"

	following = service.judge(request(["c2c4", "e7e5"], "b1c3"))
	assert not following.in_repertoire
	assert following.result == "theory"
	assert reply_of(following) == "b8c6"


def test_an_unsound_table_move_is_replaced_by_the_engines_best(
	make_catalog: CatalogFactory,
) -> None:
	answer = player(make_catalog(with_english), FakeEngine()).judge(keep([], "c2c4"))
	board = chess.Board()
	board.push_uci("c2c4")
	assert reply_of(answer) == next(iter(board.legal_moves)).uci()


def test_the_chosen_opening_goes_on_while_the_table_knows_it(make_catalog: CatalogFactory) -> None:
	service = player(make_catalog(with_english), None)
	# After three more moves (Nc3, g3, Bg2) 4...Bg7 is still listed; after it nothing is.
	moves = ["c2c4", "e7e5", "b1c3", "b8c6", "g2g3", "g7g6"]
	answer = service.judge(request(moves, "f1g2"))
	assert reply_of(answer) == "f8g7"
	last = service.judge(request([*moves, "f1g2", "f8g7"], "g1f3"))
	assert last.progress is not None
	assert last.progress.finished
	assert last.progress.line is None


@pytest.mark.parametrize("move", ["g2g4", "c4f7"])
def test_even_a_mistake_can_be_kept_and_is_counted_once(catalog: Catalog, move: str) -> None:
	service = player(catalog, FakeEngine({"g2g4": 120, "c4f7": 300}))
	moves = AFTER_BC5 if move == "c4f7" else []
	assert service.judge(request(moves, move)).counts_as_mistake
	kept = service.judge(keep(moves, move))
	assert not kept.counts_as_mistake
	assert kept.result in {"engine_mistake", "known_mistake"}
	assert kept.engine is not None
	assert kept.engine.loss_cp >= 120
	assert reply_of(kept) is not None


def test_a_costly_move_outside_the_repertoire_can_be_kept(catalog: Catalog) -> None:
	service = player(catalog, FakeEngine({"h2h3": 90}))
	assert service.judge(request(OFF_BOOK, "h2h3")).progress is None
	assert reply_of(service.judge(keep(OFF_BOOK, "h2h3"))) is not None


def test_a_transposition_leads_back_into_the_repertoire(catalog: Catalog) -> None:
	# 1.Nf3 is not a course move, but 1...e5 2.e4 Nc6 reaches the Italian course again.
	answer = player(catalog, FakeEngine()).judge(request(["g1f3", "e7e5", "e2e4", "b8c6"], "f1c4"))
	assert answer.result == "book"
	assert answer.in_repertoire


def test_a_kept_game_can_be_evaluated(catalog: Catalog) -> None:
	grade = player(catalog, FakeEngine()).grade(
		PlayGradeRequest(side="white", seed=1, moves=["a2a3"], evaluation="equal")
	)
	assert grade.evaluation is not None
	assert grade.advantages is None


# --- links to courses ----------------------------------------------------------------------


def test_a_named_opening_links_to_a_course_that_reaches_it(make_catalog: CatalogFactory) -> None:
	def change(tree: ContentTree) -> None:
		with_english(tree)
		tree.tsv_rows.append(("A40", "Queen's Pawn Game", "1. d4"))
		tree.course["side"] = "black"
		tree.line("giuoco-piano")["mistakes"] = []

	# White's only course here is the gambit; 1.e4 e5 2.Nf3 belongs to the Black course.
	catalog = make_catalog(change)
	opening = player(catalog)._theory._verdicts.named_opening(
		catalog.courses["italian-test"].lines["giuoco-piano"].played[4].key_after, "white"
	)
	assert opening is not None
	assert opening.name == "Italian Game"
	assert opening.course_id == "italian-test"
	assert opening.course_name == "Italian Game (test)"
	assert opening.course_match == "position"


def test_a_named_opening_links_to_a_course_about_the_same_opening(
	make_catalog: CatalogFactory,
) -> None:
	def change(tree: ContentTree) -> None:
		with_english(tree)
		tree.tsv_rows.append(
			("C50", "Italian Game: Hungarian Defense", "1. e4 e5 2. Nf3 Nc6 3. Bc4 Be7")
		)
		tree.tsv_rows.append(
			("C50", "Italian Game: Odd Move", "1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5 4. a3")
		)

	service = player(make_catalog(change))
	odd = service.judge(request(AFTER_BC5, "a2a3")).other_opening
	assert odd is not None
	assert (odd.course_id, odd.course_match) == ("italian-test", "opening")
	english = service.judge(request([], "c2c4")).other_opening
	assert english is not None
	assert (english.course_id, english.course_match) == (None, None)


# --- hints ---------------------------------------------------------------------------------


def test_the_course_hint_lists_every_repertoire_move_with_its_courses(catalog: Catalog) -> None:
	hint = player(catalog).hint(hint_request([], "course"))
	assert hint.in_repertoire
	assert {item.move.san: [course.id for course in item.courses] for item in hint.moves} == {
		"e4": ["italian-test"],
		"d4": ["gambit-test"],
	}


def test_the_course_has_no_hint_outside_the_repertoire(catalog: Catalog) -> None:
	hint = player(catalog).hint(hint_request(OFF_BOOK, "course"))
	assert not hint.in_repertoire
	assert hint.moves == []


def test_the_engine_hint_lists_its_best_moves_first(catalog: Catalog) -> None:
	hint = player(catalog, FakeEngine()).hint(hint_request(OFF_BOOK, "engine"))
	assert [item.loss_cp for item in hint.moves] == [0, 20, 40]
	assert player(catalog).hint(hint_request(OFF_BOOK, "engine")).moves == []


def test_a_hint_is_only_for_the_user(catalog: Catalog) -> None:
	assert_conflict(lambda: player(catalog).hint(hint_request(["e2e4"], "engine")), "wrong_turn")


# --- grading -------------------------------------------------------------------------------


@pytest.mark.parametrize(
	("score", "band", "accepted"),
	[
		(0, "equal", {"equal"}),
		(30, "equal", {"equal", "slightly_better"}),
		(31, "slightly_better", {"equal", "slightly_better"}),
		(60, "slightly_better", {"slightly_better"}),
		(100, "slightly_better", {"slightly_better", "clearly_better"}),
		(116, "clearly_better", {"clearly_better"}),
		(-31, "slightly_worse", {"equal", "slightly_worse"}),
		(-300, "clearly_worse", {"clearly_worse"}),
	],
)
def test_evaluation_bands(score: int, band: str, accepted: set[str]) -> None:
	assert evaluation_band(score, RULES) == band
	assert accepted_bands(score, RULES) == accepted


@pytest.mark.parametrize(
	("side", "right", "score"), [("white", "slightly_better", 60), ("black", "slightly_worse", -60)]
)
def test_the_evaluation_is_from_the_users_side(
	make_catalog: CatalogFactory, side: Side, right: EvaluationBand, score: int
) -> None:
	service = player(
		make_catalog(two_courses if side == "white" else black_courses), FakeEngine(score=60)
	)
	# A surprise game in both cases: 1.e4 e5 2.Nf3 a6 3.h3, or 1.e4 e5 2.a3 h6.
	moves = [*OFF_BOOK, "h2h3"] if side == "white" else ["e2e4", "e7e5", "a2a3", "h7h6"]
	grade = service.grade(PlayGradeRequest(side=side, seed=1, moves=moves, evaluation=right))
	assert grade.evaluation is not None
	assert grade.evaluation.correct
	assert grade.evaluation.score_cp == score


def test_quiz_answers_are_graded_and_explained(catalog: Catalog) -> None:
	service = player(catalog, FakeEngine())
	quiz = None
	for seed in range(6):
		answer = service.judge(request(AFTER_BC5, "c2c3", seed))
		assert answer.progress is not None
		quiz = answer.progress.quiz
		assert quiz is not None
		assert sorted(quiz.plans) == sorted(PLANS)
		assert "why" not in answer.model_dump_json()
		right = quiz.plans.index(PLANS[0])
		grade = service.grade(
			PlayGradeRequest(
				side="white",
				seed=seed,
				moves=ITALIAN,
				evaluation="equal",
				advantages=["space", "development", "material"],
				plan=right,
			)
		)
		assert grade.plan is not None
		assert grade.plan.correct
		assert grade.plan.answer == right
		assert grade.advantages is not None
		assert grade.advantages.why.provenance.origin == "ai"


@pytest.mark.parametrize(
	("chosen", "sorted_answers", "correct"),
	[
		(["space", "centre-control"], (["centre-control", "space"], [], [], []), True),
		(
			["space", "centre-control", "development"],
			(["centre-control", "space"], [], ["development"], []),
			True,
		),
		(
			["space", "development", "material"],
			(["space"], ["centre-control"], ["development"], ["material"]),
			False,
		),
		([], ([], ["centre-control", "space"], [], []), False),
	],
)
def test_advantages_are_graded_one_by_one(
	catalog: Catalog, chosen: list[Advantage], sorted_answers: object, correct: bool
) -> None:
	grade = player(catalog, FakeEngine()).grade(
		PlayGradeRequest(side="white", seed=1, moves=ITALIAN, evaluation="equal", advantages=chosen)
	)
	result = grade.advantages
	assert result is not None
	assert (result.found, result.missed, result.arguable, result.wrong) == sorted_answers
	assert result.correct is correct


@pytest.mark.parametrize(
	("chosen", "correct"),
	[(["none"], True), (["space"], True), (["space", "material"], False), ([], False)],
)
def test_no_clear_advantage_accepts_arguable_ones(
	make_catalog: CatalogFactory, chosen: list[Advantage], correct: bool
) -> None:
	def change(tree: ContentTree) -> None:
		question = tree.line("giuoco-piano")["quiz"]["advantages"]
		question |= {"correct": ["none"], "arguable": ["space"]}

	grade = player(make_catalog(change), FakeEngine()).grade(
		PlayGradeRequest(side="white", seed=1, moves=ITALIAN, evaluation="equal", advantages=chosen)
	)
	assert grade.advantages is not None
	assert grade.advantages.correct is correct


def test_without_the_engine_the_evaluation_is_not_graded(catalog: Catalog) -> None:
	grade = player(catalog).grade(
		PlayGradeRequest(side="white", seed=1, moves=ITALIAN, evaluation="equal")
	)
	assert grade.evaluation is None
	assert grade.plan is not None


# --- request errors ------------------------------------------------------------------------


def test_requests_that_do_not_fit_a_game(catalog: Catalog) -> None:
	service = player(catalog, FakeEngine())
	assert_conflict(lambda: service.judge(request(["e2e4"], "e7e5")), "wrong_turn")
	assert_conflict(
		lambda: service.opponent_move(PlayPosition(side="white", seed=1, moves=[])), "wrong_turn"
	)
	for unfinished in (["e2e4", "e7e5"], ["e2e4"]):
		grade = PlayGradeRequest(side="white", seed=1, moves=unfinished, evaluation="equal")
		assert_conflict(lambda grade=grade: service.grade(grade), "game_not_finished")  # type: ignore[misc]


def test_play_over_http(make_client: ClientFactory) -> None:
	client = make_client()
	body: dict[str, Any] = {"side": "white", "seed": 3, "moves": [], "move": "e2e4"}
	answer = client.post("/api/openings/play/judge-move", json=body).json()
	assert answer["result"] == "book"
	assert answer["progress"]["opponent_reply"] == {"uci": "e7e5", "san": "e5"}

	illegal = client.post("/api/openings/play/judge-move", json={**body, "move": "e2e5"})
	assert (illegal.status_code, illegal.json()["error"]["code"]) == (422, "illegal_move")
	bad_seed = client.post("/api/openings/play/judge-move", json={**body, "seed": -1})
	assert (bad_seed.status_code, bad_seed.json()["error"]["code"]) == (422, "validation_error")
	early = client.post(
		"/api/openings/play/grade",
		json={"side": "white", "seed": 3, "moves": ["e2e4"], "evaluation": "equal"},
	)
	assert (early.status_code, early.json()["error"]["code"]) == (409, "game_not_finished")
