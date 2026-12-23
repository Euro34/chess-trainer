"""POST /api/analysis/evaluate."""

from collections.abc import Callable
from dataclasses import replace
from typing import cast

import chess
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.chess_core.engine import EngineLine, PositionEvaluation, TopLines
from tests.conftest import ClientFactory

EVALUATE = "/api/analysis/evaluate"
TOP_LINES = "/api/analysis/top-lines"
START = chess.STARTING_FEN
FOOLS_MATE = "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3"
STALEMATE = "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"


class FakeAnalyzer:
	name: str | None = "FakeFish 1"

	def __init__(self, result: PositionEvaluation | None, lines: TopLines | None = None) -> None:
		self.result = result
		self.lines = lines
		self.calls = 0

	def evaluate(self, board: chess.Board) -> PositionEvaluation | None:
		self.calls += 1
		return self.result

	def top_lines(self, board: chess.Board, count: int) -> TopLines | None:
		self.calls += 1
		return self.lines


@pytest.fixture
def client_with(make_client: ClientFactory) -> Callable[[FakeAnalyzer], TestClient]:
	"""A started app whose runtime uses the given analyzer."""

	def build(analyzer: FakeAnalyzer) -> TestClient:
		client = make_client()
		app = cast(FastAPI, client.app)
		app.state.runtime = replace(app.state.runtime, analyzer=analyzer)
		return client

	return build


def test_without_engine_the_evaluation_is_unavailable(make_client: ClientFactory) -> None:
	answer = make_client().post(EVALUATE, json={"fen": START}).json()
	assert answer["available"] is False
	assert answer["score_cp"] is None


def test_evaluation_from_whites_point_of_view(
	client_with: Callable[[FakeAnalyzer], TestClient],
) -> None:
	result = PositionEvaluation(
		score_cp=35, mate=None, depth=18, best_move=chess.Move.from_uci("e2e4"), complete=True
	)
	client = client_with(FakeAnalyzer(result))
	answer = client.post(EVALUATE, json={"fen": START}).json()
	assert answer == {
		"available": True,
		"engine_name": "FakeFish 1",
		"depth": 18,
		"score_cp": 35,
		"mate": None,
		"best_move": {"uci": "e2e4", "san": "e4"},
		"outcome": None,
	}


@pytest.mark.parametrize(("fen", "outcome"), [(FOOLS_MATE, "checkmate"), (STALEMATE, "stalemate")])
def test_finished_games_need_no_engine(
	client_with: Callable[[FakeAnalyzer], TestClient], fen: str, outcome: str
) -> None:
	analyzer = FakeAnalyzer(None)
	client = client_with(analyzer)
	answer = client.post(EVALUATE, json={"fen": fen}).json()
	assert answer["outcome"] == outcome
	assert analyzer.calls == 0


@pytest.mark.parametrize("fen", ["not a fen", "8/8/8/8/8/8/8/8 w - - 0 1"])
def test_invalid_positions_are_rejected(make_client: ClientFactory, fen: str) -> None:
	response = make_client().post(EVALUATE, json={"fen": fen})
	assert response.status_code == 422
	assert response.json()["error"]["code"] == "invalid_fen"


def _line(score_cp: int, *uci: str) -> EngineLine:
	return EngineLine(score_cp=score_cp, mate=None, moves=tuple(map(chess.Move.from_uci, uci)))


def test_top_lines_are_written_in_san_and_cut_short(
	client_with: Callable[[FakeAnalyzer], TestClient],
) -> None:
	long_line = [
		*("g1f3", "b8c6", "f1c4", "g8f6", "d2d3", "f8c5"),
		*("c2c3", "d7d6", "e1g1", "e8g8", "f1e1"),
	]
	lines = TopLines(
		lines=(_line(30, "e2e4", "e7e5"), _line(25, "d2d4", "d7d5"), _line(20, *long_line)),
		depth=16,
		complete=True,
	)
	answer = client_with(FakeAnalyzer(None, lines)).post(TOP_LINES, json={"fen": START}).json()
	assert answer["available"] is True
	assert answer["engine_name"] == "FakeFish 1"
	assert answer["depth"] == 16
	assert [line["score_cp"] for line in answer["lines"]] == [30, 25, 20]
	assert [move["san"] for move in answer["lines"][0]["moves"]] == ["e4", "e5"]
	third = [move["san"] for move in answer["lines"][2]["moves"]]
	assert third[:3] == ["Nf3", "Nc6", "Bc4"]
	assert len(third) == 10  # TOP_LINE_MAX_PLIES


def test_top_lines_without_engine_are_unavailable(make_client: ClientFactory) -> None:
	answer = make_client().post(TOP_LINES, json={"fen": START}).json()
	assert answer == {
		"available": False,
		"engine_name": None,
		"depth": None,
		"lines": [],
		"outcome": None,
	}


def test_top_lines_of_a_finished_game_need_no_engine(
	client_with: Callable[[FakeAnalyzer], TestClient],
) -> None:
	analyzer = FakeAnalyzer(None)
	answer = client_with(analyzer).post(TOP_LINES, json={"fen": FOOLS_MATE}).json()
	assert answer["outcome"] == "checkmate"
	assert answer["lines"] == []
	assert analyzer.calls == 0


def test_top_lines_reject_invalid_positions(make_client: ClientFactory) -> None:
	response = make_client().post(TOP_LINES, json={"fen": "not a fen"})
	assert response.status_code == 422
	assert response.json()["error"]["code"] == "invalid_fen"
