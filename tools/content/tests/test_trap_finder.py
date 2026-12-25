"""The trap search with invented explorer answers and a fake engine."""

import json
from collections.abc import Sequence
from pathlib import Path

import chess
import pytest
from tests.content_tree import COURSE_ID, ContentTree

from app.chess_core.engine import PositionEvaluation
from app.modules.openings.content.catalog import Catalog, load_catalog
from tools.content.explorer import MoveStat, PositionStats
from tools.content.trap_finder import (
	Crawler,
	TrapPosition,
	check_position,
	line_position,
	measure_position,
)
from tools.content.trap_report import describe, write_candidates

# 1.e4 e5 2.Qh5: most answer 2...Nc6, but many lose at once with 2...Ke7 or 2...g6.
SCHOLAR = ("e2e4", "e7e5", "d1h5")


def stat(uci: str, games: int, white_score: float = 0.5) -> MoveStat:
	white = round(games * white_score)
	return MoveStat(uci, uci, white, 0, games - white)


ANSWERS: dict[tuple[str, ...], list[MoveStat]] = {
	(): [stat("e2e4", 90_000), stat("a2a3", 100)],
	("e2e4",): [stat("e7e5", 60_000), stat("c7c5", 30_000)],
	("e2e4", "e7e5"): [stat("g1f3", 50_000), stat("d1h5", 10_000, 0.6)],
	SCHOLAR: [stat("b8c6", 6_000, 0.5), stat("g7g6", 3_000, 0.8), stat("e8e7", 1_000, 1.0)],
	("e2e4", "e7e5", "g1f3"): [stat("b8c6", 50_000)],
}


def stats(replies: Sequence[MoveStat]) -> PositionStats:
	return PositionStats(sum(reply.games for reply in replies), tuple(replies))


class FakeExplorer:
	"""Knows some answers and counts the requests that were not cached."""

	def __init__(self, answers: dict[tuple[str, ...], list[MoveStat]] = ANSWERS) -> None:
		self.answers = answers
		self.requested: list[tuple[str, ...]] = []

	def beginner_stats(self, uci_moves: Sequence[str]) -> PositionStats:
		moves = tuple(uci_moves)
		if moves not in self.requested:
			self.requested.append(moves)
		return stats(self.answers.get(moves, []))

	def is_cached(self, uci_moves: Sequence[str]) -> bool:
		return tuple(uci_moves) in self.requested


class FakeEvaluator:
	"""White's score is 0, or what `scores` says after a move."""

	def __init__(self, scores: dict[str, int]) -> None:
		self._scores = scores

	def evaluate(self, board: chess.Board) -> PositionEvaluation:
		last = board.peek().uci() if board.move_stack else ""
		best = next(iter(board.legal_moves), None)
		return PositionEvaluation(self._scores.get(last, 0), None, 15, best, True)


@pytest.fixture
def catalog(tmp_path: Path) -> Catalog:
	tree = ContentTree(tmp_path / "content")
	tree.tsv_rows += [
		("C20", "King's Pawn Game: Wayward Queen Attack", "1. e4 e5 2. Qh5"),
		("C20", "King's Pawn Game: Napoleon Attack", "1. e4 e5 2. Qf3"),
	]
	return load_catalog(tree.write()).catalog


def scholar_position(replies: Sequence[MoveStat] = ANSWERS[SCHOLAR]) -> TrapPosition:
	return TrapPosition(SCHOLAR, chess.WHITE, 0.6, False, 0.1, 10_000, tuple(replies))


def test_the_search_finds_positions_with_uneven_results(catalog: Catalog) -> None:
	found = Crawler(FakeExplorer(), catalog, max_requests=100).run()
	scholar = next(position for position in found if position.moves == SCHOLAR)
	assert scholar.setter == chess.WHITE
	assert scholar.games == 10_000
	assert scholar.score_gain == pytest.approx(0.64 - 0.5, abs=0.01)
	# Two of three players answer 1.e4 with e5.
	assert scholar.reach == pytest.approx(2 / 3)
	# 2.Nf3 is popular but even, and 1.a3 has too few games.
	assert {position.moves for position in found} == {SCHOLAR}


def test_a_course_search_starts_after_the_moves_its_lines_share(catalog: Catalog) -> None:
	"""Both lines share 1.e4 e5 2.Nf3 Nc6 3.Bc4; Black sets the traps against this course."""
	entry = ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4")
	trap = (*entry, "c6d4")
	answers = {
		(): [stat("e2e4", 90_000)],
		entry: [stat("c6d4", 5_000, 0.3), stat("f8c5", 9_000)],
		trap: [stat("f3e5", 3_000, 0.1), stat("f3d4", 2_000)],
	}
	explorer = FakeExplorer(answers)
	found = Crawler(explorer, catalog, max_requests=100).run_course(catalog.courses[COURSE_ID])
	assert [(position.moves, position.setter) for position in found] == [(trap, chess.BLACK)]
	# Nothing before the course is searched: the empty board only gives the average result.
	assert all(moves == () or moves[:5] == entry for moves in explorer.requested)


def test_the_search_stops_at_the_request_limit(catalog: Catalog) -> None:
	explorer = FakeExplorer()
	Crawler(explorer, catalog, max_requests=3).run()
	assert len(explorer.requested) == 3


def test_a_second_run_uses_what_is_cached(catalog: Catalog) -> None:
	explorer = FakeExplorer()
	Crawler(explorer, catalog, max_requests=3).run()
	known = len(explorer.requested)
	Crawler(explorer, catalog, max_requests=100).run()
	assert SCHOLAR in explorer.requested
	assert len(explorer.requested) > known


def test_the_engine_confirms_a_trap(catalog: Catalog, tmp_path: Path) -> None:
	evaluator = FakeEvaluator({"g7g6": 500, "e8e7": 99_999})
	candidate = check_position(scholar_position(), evaluator, catalog)
	assert candidate is not None
	assert candidate.name == "C20 King's Pawn Game: Wayward Queen Attack"
	assert [(fall.uci, fall.share) for fall in candidate.falls] == [("g7g6", 0.3), ("e8e7", 0.1)]
	assert candidate.fall_share == pytest.approx(0.4)

	report = write_candidates([candidate], 1000, tmp_path / "reports").read_text(encoding="utf-8")
	assert "g7g6 30% (-500), e8e7 10% (mate)" in report
	data = json.loads((tmp_path / "reports" / "candidates.json").read_text(encoding="utf-8"))
	assert data["candidates"][0]["moves"] == "e4 e5 Qh5"


@pytest.mark.parametrize(
	"scores",
	[
		pytest.param({"g7g6": 149, "e8e7": 500}, id="too few fall for it"),
		pytest.param({"d1h5": -151, "g7g6": 500, "e8e7": 500}, id="the trap costs too much"),
	],
)
def test_uneven_results_alone_are_not_a_trap(catalog: Catalog, scores: dict[str, int]) -> None:
	assert check_position(scholar_position(), FakeEvaluator(scores), catalog) is None


def test_an_author_sees_the_numbers_of_a_line_that_is_no_trap(catalog: Catalog) -> None:
	position = line_position(FakeExplorer(), SCHOLAR)
	measured = measure_position(position, FakeEvaluator({"g7g6": 149}), catalog)
	assert measured is not None
	assert position.setter == chess.WHITE
	text = describe(measured)
	assert "NOT a trap by our limits: 0.0% fall in 10,000 games" in text
	assert "-149" in text
