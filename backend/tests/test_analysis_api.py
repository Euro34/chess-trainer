"""POST /api/analysis/evaluate."""

from collections.abc import Callable
from dataclasses import replace
from typing import cast

import chess
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.chess_core.engine import PositionEvaluation
from tests.conftest import ClientFactory

EVALUATE = "/api/analysis/evaluate"
START = chess.STARTING_FEN
FOOLS_MATE = "rnb1kbnr/pppp1ppp/8/4p3/6Pq/5P2/PPPPP2P/RNBQKBNR w KQkq - 1 3"
STALEMATE = "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"


class FakeAnalyzer:
	name: str | None = "FakeFish 1"

	def __init__(self, result: PositionEvaluation | None) -> None:
		self.result = result
		self.calls = 0

	def evaluate(self, board: chess.Board) -> PositionEvaluation | None:
		self.calls += 1
		return self.result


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
