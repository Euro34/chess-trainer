"""Rated games, blocked replies, traps and the review of the random opening player."""

from dataclasses import replace

import chess
import pytest

from app.modules.openings.content.catalog import Catalog
from app.modules.openings.play_game import PlayRules
from app.modules.openings.play_schemas import (
	BlockedMove,
	BlockedReplies,
	PlayMode,
	PlayMoveRequest,
	PlayPosition,
	PlayReview,
	SurpriseFrequency,
)
from app.modules.openings.schemas import Side
from tests.conftest import CatalogFactory
from tests.content_tree import ContentTree, scholars_mate
from tests.play_helpers import (
	AFTER_BC5,
	ITALIAN,
	OFF_BOOK,
	RULES,
	FakeEngine,
	assert_conflict,
	black_courses,
	hint_request,
	key_after,
	player,
	reply_of,
	two_courses,
	with_english,
)

TRAPS = replace(RULES, trap_share=1)


def with_trap(tree: ContentTree) -> None:
	black_courses(tree)
	tree.traps.append(scholars_mate())


@pytest.fixture
def catalog(make_catalog: CatalogFactory) -> Catalog:
	return make_catalog(two_courses)


def game(
	moves: list[str],
	*,
	side: Side = "white",
	mode: PlayMode = "training",
	seed: int = 1,
	surprise: SurpriseFrequency = "never",
	blocked: BlockedReplies | None = None,
) -> PlayPosition:
	return PlayPosition(
		side=side,
		mode=mode,
		seed=seed,
		surprise=surprise,
		blocked=blocked or BlockedReplies(),
		moves=moves,
	)


def move_in(position: PlayPosition, move: str) -> PlayMoveRequest:
	return PlayMoveRequest(**position.model_dump(), move=move)


# --- rated games ---------------------------------------------------------------------------


@pytest.mark.parametrize("move", ["e2e4", "a2a3", "g2g4"])
def test_a_rated_game_accepts_every_move_without_a_word(catalog: Catalog, move: str) -> None:
	service = player(catalog, FakeEngine({"g2g4": 400}))
	answer = service.judge(move_in(game([], mode="rated"), move))
	assert answer.result == "accepted"
	assert answer.progress is not None
	assert not answer.counts_as_mistake
	assert answer.expected_moves == []
	assert (answer.engine, answer.mistake, answer.other_opening) == (None, None, None)


def test_a_rated_game_goes_on_after_a_listed_mistake(catalog: Catalog) -> None:
	answer = player(catalog, FakeEngine()).judge(move_in(game(AFTER_BC5, mode="rated"), "c4f7"))
	assert answer.result == "accepted"
	assert reply_of(answer) is not None


def test_a_rated_game_has_no_hints(catalog: Catalog) -> None:
	request = hint_request([], "engine").model_copy(update={"mode": "rated"})
	assert_conflict(lambda: player(catalog, FakeEngine()).hint(request), "no_hints")


# --- the review ----------------------------------------------------------------------------


def verdicts(review: PlayReview) -> dict[str, str | None]:
	return {move.move.san: move.verdict for move in review.moves if move.by_user}


def test_the_review_looks_at_theory_before_the_engine(make_catalog: CatalogFactory) -> None:
	def change(tree: ContentTree) -> None:
		with_english(tree)
		tree.tsv_rows.append(("A00", "Grob Opening", "1. g4"))

	# The engine dislikes both moves, but the table knows the first.
	engine = FakeEngine({"g2g4": 90, "h2h3": 90})
	review = player(make_catalog(change), engine).review(game(["g2g4", "e7e5", "h2h3"]))
	assert verdicts(review) == {"g4": "theory", "h3": "mistake"}
	grob = review.moves[0]
	assert grob.theory is not None
	assert grob.theory.opening == "Grob Opening"
	# What it costs is still told.
	assert grob.engine is not None
	assert grob.engine.loss_cp == 90
	assert [known.move.san for known in grob.theory_moves][:2] == ["d4", "e4"]
	assert grob.theory_moves[0].courses[0].id == "gambit-test"
	assert review.mistakes == 1


@pytest.mark.parametrize(
	("loss", "verdict"), [(25, "good"), (26, "inaccuracy"), (50, "inaccuracy"), (51, "mistake")]
)
def test_moves_outside_theory_are_marked_by_their_cost(
	catalog: Catalog, loss: int, verdict: str
) -> None:
	review = player(catalog, FakeEngine({"a2a3": loss})).review(game(["a2a3"]))
	assert verdicts(review) == {"a3": verdict}


def test_a_listed_mistake_is_explained_in_the_review(catalog: Catalog) -> None:
	review = player(catalog, FakeEngine({"c4f7": 300})).review(game([*AFTER_BC5, "c4f7"]))
	last = review.moves[-1]
	assert last.verdict == "mistake"
	assert last.mistake is not None
	assert last.mistake.title == "Too early"
	assert last.theory is None


def test_the_score_counts_lost_winning_chances_outside_theory(catalog: Catalog) -> None:
	def score(losses: dict[str, int], moves: list[str]) -> float | None:
		return player(catalog, FakeEngine(losses)).review(game(moves)).score

	assert score({"e2e4": 500}, ITALIAN) == 1
	assert score({"a2a3": 0}, ["a2a3"]) == 1
	small, large = score({"a2a3": 40}, ["a2a3"]), score({"a2a3": 150}, ["a2a3"])
	assert small is not None
	assert large is not None
	assert 1 > small > large > 0
	assert score({"a2a3": 2000}, ["a2a3"]) == 0


def test_without_the_engine_only_theory_can_be_scored(catalog: Catalog) -> None:
	service = player(catalog)
	assert service.review(game(ITALIAN)).score == 1
	unknown = service.review(game(["a2a3"]))
	assert verdicts(unknown) == {"a3": "unknown"}
	assert unknown.score is None


def test_only_a_finished_game_is_reviewed(catalog: Catalog) -> None:
	service = player(catalog)
	for moves in (["e2e4"], ["e2e4", "e7e5"], []):
		assert_conflict(lambda moves=moves: service.review(game(moves)), "game_not_finished")  # type: ignore[misc]


def test_a_blunder_is_told_in_the_review(catalog: Catalog) -> None:
	review = player(catalog, FakeEngine({"a7a6": 150})).review(game([*OFF_BOOK, "h2h3"]))
	assert review.surprise is not None
	assert (review.surprise.kind, review.surprise.ply) == ("blunder", 4)
	assert review.surprise.loss_cp == 150
	assert review.surprise.trap is None


def test_the_engines_own_reply_is_not_called_a_blunder(catalog: Catalog) -> None:
	assert player(catalog, FakeEngine()).review(game([*OFF_BOOK, "h2h3"])).surprise is None


# --- traps ---------------------------------------------------------------------------------


def play_black(
	catalog: Catalog, answers: list[str], rules: PlayRules = TRAPS, seed: int = 1
) -> list[str]:
	"""White's moves (with ours) when Black gives these answers in a rated game."""
	service = player(catalog, FakeEngine(by_order=True), rules)
	position = game([], side="black", mode="rated", seed=seed, surprise="always")
	first = service.opponent_move(position).opponent_reply
	assert first is not None
	moves = [first.uci]
	for answer in answers:
		board = chess.Board()
		for uci in moves:
			board.push_uci(uci)
		if chess.Move.from_uci(answer) not in board.legal_moves:
			break
		position = position.model_copy(update={"moves": moves})
		reply = reply_of(service.judge(move_in(position, answer)))
		moves = [*moves, answer, *([reply] if reply else [])]
	return moves


@pytest.mark.parametrize("seed", range(5))
def test_the_bot_steers_into_a_trap(make_catalog: CatalogFactory, seed: int) -> None:
	moves = play_black(make_catalog(with_trap), ["e7e5", "b8c6"], seed=seed)
	assert moves == ["e2e4", "e7e5", "d1h5", "b8c6", "f1c4"]


def test_no_trap_without_a_surprise(make_catalog: CatalogFactory) -> None:
	service = player(make_catalog(with_trap), FakeEngine(by_order=True), TRAPS)
	replies = {
		reply_of(service.judge(move_in(game(["e2e4"], side="black", seed=seed), "e7e5")))
		for seed in range(20)
	}
	assert replies == {"g1f3"}


def test_the_bot_goes_on_when_the_user_avoids_the_trap(make_catalog: CatalogFactory) -> None:
	# 2...Nf6 leaves the way to the trap: the engine answers, and nothing is called a trap.
	moves = play_black(make_catalog(with_trap), ["e7e5", "g8f6"])
	assert len(moves) == 5
	review = player(make_catalog(with_trap), FakeEngine()).review(
		game(moves[:4], side="black", surprise="always")
	)
	assert review.surprise is None


SET_TRAP = ["e2e4", "e7e5", "d1h5", "b8c6", "f1c4"]


def test_falling_into_a_trap_is_a_listed_mistake(make_catalog: CatalogFactory) -> None:
	service = player(make_catalog(with_trap), FakeEngine(), TRAPS)
	answer = service.judge(move_in(game(SET_TRAP, side="black"), "g8f6"))
	assert answer.result == "known_mistake"
	assert answer.mistake is not None
	assert [move.san for move in answer.mistake.refutation] == ["Qxf7#"]


@pytest.mark.parametrize(("reply", "fell"), [("g8f6", True), ("g7g6", False)])
def test_the_review_tells_the_trap_and_the_measured_share(
	make_catalog: CatalogFactory, reply: str, fell: bool
) -> None:
	service = player(make_catalog(with_trap), FakeEngine(), TRAPS)
	surprise = service.review(game([*SET_TRAP, reply], side="black")).surprise
	assert surprise is not None
	assert (surprise.kind, surprise.ply, surprise.move.san) == ("trap", 5, "Bc4")
	assert surprise.trap is not None
	assert surprise.trap.fell_for_it == fell
	assert surprise.trap.answer_move.san == "g6"
	assert (surprise.trap.fall_share, surprise.trap.games) == (0.4, 1000)


def test_after_a_trap_the_user_answers_three_times(make_catalog: CatalogFactory) -> None:
	moves = play_black(make_catalog(with_trap), ["e7e5", "b8c6", "g7g6"])
	service = player(make_catalog(with_trap), FakeEngine(by_order=True), TRAPS)
	for number in range(2, 5):
		board = chess.Board()
		for uci in moves:
			board.push_uci(uci)
		answer = next(iter(board.legal_moves)).uci()
		progress = service.judge(
			move_in(game(moves, side="black", mode="rated", surprise="always"), answer)
		).progress
		assert progress is not None
		assert progress.finished == (number == 3)
		if progress.opponent_reply is None:
			break
		moves = [*moves, answer, progress.opponent_reply.uci]


# --- blocked replies -----------------------------------------------------------------------


def blocked_move(moves: list[str], move: str) -> BlockedReplies:
	return BlockedReplies(moves=[BlockedMove(position_key=key_after(moves), uci=move)])


def test_a_blocked_reply_is_not_played(catalog: Catalog) -> None:
	service = player(catalog)
	blocked = blocked_move(ITALIAN[:5], "f8c5")
	replies = {
		reply_of(service.judge(move_in(game(ITALIAN[:4], seed=seed, blocked=blocked), "f1c4")))
		for seed in range(20)
	}
	assert replies == {"g8f6"}


def test_a_block_holds_for_every_move_order(catalog: Catalog) -> None:
	# 1.Nf3 e5?! 2.e4 reaches the position after 1.e4 e5 2.Nf3, where 2...Nc6 is blocked.
	blocked = blocked_move(["e2e4", "e7e5", "g1f3"], "b8c6")
	answer = player(catalog, FakeEngine()).judge(
		move_in(game(["g1f3", "e7e5"], blocked=blocked), "e2e4")
	)
	assert reply_of(answer) not in {None, "b8c6"}


def test_the_table_answers_when_every_course_reply_is_blocked(
	make_catalog: CatalogFactory,
) -> None:
	blocked = blocked_move(["e2e4"], "e7e5")
	answer = player(make_catalog(with_english)).judge(move_in(game([], blocked=blocked), "e2e4"))
	assert reply_of(answer) == "c7c5"


def test_the_engine_answers_when_the_table_is_blocked_too(make_catalog: CatalogFactory) -> None:
	first = next(iter(_board(["e2e4"]).legal_moves)).uci()
	moves = [
		BlockedMove(position_key=key_after(["e2e4"]), uci=uci) for uci in ("e7e5", "c7c5", first)
	]
	blocked = BlockedReplies(moves=moves)
	answer = player(make_catalog(with_english), FakeEngine()).judge(
		move_in(game([], blocked=blocked), "e2e4")
	)
	assert reply_of(answer) not in {None, "e7e5", "c7c5", first}


def test_a_blocked_opening_is_not_entered(catalog: Catalog) -> None:
	blocked = BlockedReplies(openings=["Italian Game: Giuoco Piano"])
	service = player(catalog)
	replies = {
		reply_of(service.judge(move_in(game(ITALIAN[:4], seed=seed, blocked=blocked), "f1c4")))
		for seed in range(20)
	}
	assert replies == {"g8f6"}


def test_the_bot_plays_on_in_a_blocked_opening_the_user_chose(catalog: Catalog) -> None:
	# 3.Bc4 is the user's move, and the variations belong to the opening they chose.
	blocked = BlockedReplies(openings=["Italian Game"])
	answer = player(catalog).judge(move_in(game(ITALIAN[:4], blocked=blocked), "f1c4"))
	assert reply_of(answer) in {"f8c5", "g8f6"}


def test_a_blocked_trap_is_not_set(make_catalog: CatalogFactory) -> None:
	service = player(make_catalog(with_trap), FakeEngine(by_order=True), TRAPS)
	position = game(
		["e2e4"], side="black", surprise="always", blocked=blocked_move(["e2e4", "e7e5"], "d1h5")
	)
	assert reply_of(service.judge(move_in(position, "e7e5"))) != "d1h5"


def _board(moves: list[str]) -> chess.Board:
	board = chess.Board()
	for uci in moves:
		board.push_uci(uci)
	return board
