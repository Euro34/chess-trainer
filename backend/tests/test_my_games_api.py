"""The My Games API end to end, with a fake Chess.com and a fake engine (no live calls)."""

import threading
import time
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any

import chess
import pytest
from fastapi.testclient import TestClient

from app.chess_core.engine import PositionEvaluation
from app.chess_core.positions import position_key
from app.modules.game_analysis.engine_check import PositionEvaluator
from app.modules.game_analysis.state import MyGamesState
from tests.chesscom_fixtures import (
	ARCHIVES_URL,
	GIUOCO,
	ME,
	SICILIAN,
	TWO_KNIGHTS,
	FakeTransport,
	game,
	month_url,
	serve_months,
)
from tests.conftest import ClientFactory
from tests.content_tree import COURSE_ID

BASE = "/api/my-games"
POLL_SECONDS = 0.02
JOB_TIMEOUT_SECONDS = 10.0
DEVIATION = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "d3"]
OPPONENT_LEAVES = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Be7", "d3"]
ITALIAN_FEN = "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3"
GIUOCO_PIANO_FEN = "r1bqk1nr/pppp1ppp/2n5/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4"
TWO_KNIGHTS_FEN = "r1bqkb1r/pppp1ppp/2n2n2/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4"


class FakeEvaluator:
	"""Scores from a table (White's view); every other position is 0 with no best move."""

	def __init__(self, scores: Mapping[str, tuple[int, str | None]]) -> None:
		self._scores = scores
		self.calls = 0

	def evaluate(self, board: chess.Board) -> PositionEvaluation | None:
		self.calls += 1
		score, best = self._scores.get(position_key(board), (0, None))
		move = chess.Move.from_uci(best) if best else None
		return PositionEvaluation(score, None, 10, move, complete=True)


def after(sans: Sequence[str]) -> str:
	board = chess.Board()
	for san in sans:
		board.push_san(san)
	return position_key(board)


@pytest.fixture
def setup(make_client: ClientFactory) -> tuple[TestClient, FakeTransport, FakeEvaluator]:
	client = make_client()
	state: MyGamesState = client.app.state.runtime.my_games  # type: ignore[attr-defined]
	transport = FakeTransport()
	# 3.Bc4 Bc5 4.d3 is scored as a 2-pawn mistake; the engine prefers 4.c3.
	evaluator = FakeEvaluator({after(DEVIATION[:6]): (0, "c2c3"), after(DEVIATION): (-200, None)})

	@contextmanager
	def factory() -> Iterator[PositionEvaluator]:
		yield evaluator

	state.transport = transport
	state.sleep = lambda _: None
	state.evaluator_factory = factory
	return client, transport, evaluator


def wait(client: TestClient, job: dict[str, Any]) -> dict[str, Any]:
	deadline = time.monotonic() + JOB_TIMEOUT_SECONDS
	while job["status"] == "running":
		assert time.monotonic() < deadline, "job did not finish"
		time.sleep(POLL_SECONDS)
		job = client.get(f"{BASE}/jobs/{job['id']}").json()
	return job


def run_import(client: TestClient, **body: Any) -> dict[str, Any]:
	response = client.post(f"{BASE}/imports", json={"username": "Test_Player", **body})
	assert response.status_code == 202, response.text
	return wait(client, response.json())


def standard_months() -> dict[str, list[dict[str, Any]]]:
	"""Two months: 6 Italian games as White, 2 Sicilians as Black, and unusable games."""
	november = [
		game(1, GIUOCO, winner="white"),
		game(2, DEVIATION, winner="black"),
		game(3, DEVIATION, winner=None),
		game(4, OPPONENT_LEAVES, winner="white"),
		game(5, extra={"rules": "chess960"}),
		game(6, extra={"pgn": '[Result "1-0"]\n\n1-0'}),
	]
	december = [
		game(10, TWO_KNIGHTS, winner="white", end_time=datetime(2026, 12, 3, tzinfo=UTC)),
		game(11, DEVIATION, winner="black", end_time=datetime(2026, 12, 4, tzinfo=UTC)),
		game(
			12, SICILIAN, color="black", winner="black", end_time=datetime(2026, 12, 5, tzinfo=UTC)
		),
		game(
			13, SICILIAN, color="black", winner="white", end_time=datetime(2026, 12, 6, tzinfo=UTC)
		),
		game(14, time_control="60", extra={"time_class": "bullet"}),
		game(15, extra={"rated": False}),
	]
	return {"2026/11": november, "2026/12": december}


def test_import_filters_skips_and_reports(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, standard_months())
	job = run_import(client, count=100, time_class="blitz", rated_only=True)
	assert job["status"] == "done", job
	result = job["import_result"]
	assert (result["requested"], result["found"], result["new"]) == (100, 8, 8)
	assert {item["reason"]: item["count"] for item in result["skipped"]} == {
		"variant": 1,
		"no_moves": 1,
	}
	# The bullet game and the casual game.
	assert result["filtered_out"] == 2
	assert result["archives_read"] == 2
	assert all(url.startswith("https://api.chess.com/pub/") for url, _ in transport.requests)

	(player,) = client.get(f"{BASE}/players").json()
	assert player["username"] == ME
	assert player["stored_games"] == 8
	assert player["source"] == "Chess.com"


def test_import_stops_at_the_newest_n_games(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, standard_months())
	job = run_import(client, count=50, time_class="all", rated_only=False)
	assert job["import_result"]["found"] == 10
	transport.requests.clear()
	serve_months(transport, standard_months())
	job = run_import(client, count=50, time_class="all", rated_only=False)
	assert job["import_result"]["new"] == 0, "re-importing must not duplicate games"


def test_import_reads_only_as_many_months_as_needed(setup: Any) -> None:
	client, transport, _ = setup
	months = {
		"2026/11": [game(n) for n in range(1, 3)],
		"2026/12": [game(n) for n in range(20, 80)],
	}
	serve_months(transport, months)
	job = run_import(client, count=50)
	assert job["import_result"]["found"] == 50
	assert job["import_result"]["archives_read"] == 1
	assert month_url("2026/11") not in [url for url, _ in transport.requests]


def test_import_says_when_fewer_games_exist(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, {"2026/12": [game(1), game(2)]})
	job = run_import(client, count=200)
	assert (job["import_result"]["requested"], job["import_result"]["found"]) == (200, 2)


def test_import_counts_games_with_unknown_rated_status(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, {"2026/12": [game(1, drop=["rated"]), game(2)]})
	job = run_import(client, count=100, rated_only=True)
	assert (job["import_result"]["found"], job["import_result"]["rated_unknown"]) == (2, 1)


def test_import_errors_become_failed_jobs(setup: Any) -> None:
	client, transport, _ = setup
	job = run_import(client)
	assert job["status"] == "failed"
	assert job["error"]["code"] == "player_not_found"
	transport.add(ARCHIVES_URL, status=429)
	job = run_import(client)
	assert job["error"]["code"] == "rate_limited"


def test_invalid_username_is_rejected_before_any_request(setup: Any) -> None:
	client, transport, _ = setup
	response = client.post(f"{BASE}/imports", json={"username": "../admin"})
	assert response.status_code == 422
	assert response.json()["error"]["code"] == "invalid_username"
	assert transport.requests == []


@pytest.mark.parametrize("count", [0, 10, 1000])
def test_only_offered_counts_are_accepted(setup: Any, count: int) -> None:
	client, _, _ = setup
	response = client.post(f"{BASE}/imports", json={"username": ME, "count": count})
	assert response.status_code == 422


def test_report(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, standard_months())
	run_import(client, count=100, time_class="all", rated_only=False)
	report = client.get(f"{BASE}/players/{ME}/report").json()
	assert report["games"] == 10
	sides = {side["color"]: side["stats"] for side in report["sides"]}
	assert (sides["black"]["games"], sides["black"]["wins"], sides["black"]["losses"]) == (2, 1, 1)
	assert sides["white"]["games"] == 8
	assert {item["time_class"]: item["games"] for item in report["time_classes"]} == {
		"blitz": 9,
		"bullet": 1,
	}
	families = {(row["color"], row["family"]): row for row in report["openings"]}
	italian = families[("white", "Italian Game")]
	assert italian["stats"]["games"] == 8
	variations = {row["variation"]: row["stats"]["games"] for row in italian["variations"]}
	assert variations == {"Giuoco Piano": 6, None: 1, "Two Knights Defense": 1}
	assert families[("black", "Sicilian Defense")]["stats"]["games"] == 2
	# The test course starts after 3.Bc4, named "Italian Game": that family links to it.
	course = {"course_id": COURSE_ID, "course_name": "Italian Game (test)"}
	assert italian["course"] == course
	assert all(variation["course"] == course for variation in italian["variations"])
	assert families[("black", "Sicilian Defense")]["course"] is None
	# Previews show the position each name first describes; games without a variation name
	# share the family's position.
	assert italian["preview_fen"] == ITALIAN_FEN
	previews = {row["variation"]: row["preview_fen"] for row in italian["variations"]}
	assert previews == {
		"Giuoco Piano": GIUOCO_PIANO_FEN,
		None: ITALIAN_FEN,
		"Two Knights Defense": TWO_KNIGHTS_FEN,
	}
	assert families[("black", "Sicilian Defense")]["preview_fen"] is not None
	# Ten games or fewer per opening: no labels, so no strongest or weakest.
	assert report["strongest"] == []
	assert report["weakest"] == []
	assert italian["stats"]["label"] == "too_few_games"
	assert report["analysis"]["checked"] == 0
	assert italian["evaluation"]["checked"] == 0
	assert report["analysis"]["engine_available"] is True

	(suggestion,) = [item for item in report["train_next"] if item["kind"] == "deviation"]
	assert suggestion["course_id"] == COURSE_ID
	assert suggestion["line_id"] == "giuoco-piano"
	assert (
		"In 3 games you played d3 (White's move 4) where the course plays c3."
		in (suggestion["reason"])
	)
	assert "..." not in suggestion["reason"]


def test_report_time_class_filter(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, standard_months())
	run_import(client, count=100, time_class="all", rated_only=False)
	report = client.get(f"{BASE}/players/{ME}/report", params={"time_class": "bullet"}).json()
	assert report["games"] == 1
	assert report["time_class"] == "bullet"


def test_opening_detail(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, standard_months())
	run_import(client, count=100, time_class="blitz")
	params = {"color": "white", "family": "Italian Game"}
	detail = client.get(f"{BASE}/players/{ME}/opening", params=params).json()
	assert detail["row"]["stats"]["games"] == 6
	(course,) = detail["courses"]
	assert (course["entered"], course["left_by_me"], course["left_by_opponent"]) == (6, 3, 1)
	assert (course["reached_line_end"], course["ended_in_course"]) == (2, 0)
	(deviation,) = detail["deviations"]
	assert (deviation["played"]["san"], deviation["count"], deviation["ply"]) == ("d3", 3, 7)
	assert [move["san"] for move in deviation["course_moves"]] == ["c3"]
	(uncovered,) = detail["uncovered"]
	assert (uncovered["played"]["san"], uncovered["count"]) == ("Be7", 1)
	assert detail["games"][0]["url"] == "https://www.chess.com/game/live/11"
	assert detail["games"][0]["opening"] == "Italian Game: Giuoco Piano"
	assert detail["games"][0]["checked"] is False

	variation = client.get(
		f"{BASE}/players/{ME}/opening", params={**params, "variation": "Giuoco Piano"}
	).json()
	assert variation["row"]["stats"]["games"] == 4
	family_only = client.get(f"{BASE}/players/{ME}/opening", params={**params, "variation": ""})
	assert family_only.json()["row"]["stats"]["games"] == 1
	missing = client.get(f"{BASE}/players/{ME}/opening", params={**params, "family": "Nope"})
	assert missing.status_code == 404


def test_engine_check_finds_repeated_mistakes(setup: Any) -> None:
	client, transport, evaluator = setup
	serve_months(transport, standard_months())
	run_import(client, count=100, time_class="blitz")
	response = client.post(f"{BASE}/players/{ME}/analysis")
	assert response.status_code == 202
	job = wait(client, response.json())
	assert job["status"] == "done", job
	result = job["analysis_result"]
	assert (result["games"], result["analysed"], result["incomplete"]) == (8, 8, 0)
	assert result["positions_from_cache"] > 0, "shared positions are evaluated once"
	calls = evaluator.calls

	report = client.get(f"{BASE}/players/{ME}/report").json()
	assert report["analysis"]["checked"] == 8
	italian = next(row for row in report["openings"] if row["family"] == "Italian Game")
	evaluation = italian["evaluation"]
	assert evaluation["checked"] == 6
	# Three games end right after 4.d3 (-200 for me); the other three end level.
	assert evaluation["average_cp"] == pytest.approx(-100)
	mistakes = [item for item in report["train_next"] if item["kind"] == "mistake"]
	assert mistakes
	assert "d3 (White's move 4)" in mistakes[0]["title"]
	assert "The engine preferred c3." in mistakes[0]["reason"]

	detail = client.get(
		f"{BASE}/players/{ME}/opening", params={"color": "white", "family": "Italian Game"}
	).json()
	(mistake,) = detail["mistakes"]
	assert (mistake["played"]["san"], mistake["best"]["san"], mistake["count"]) == ("d3", "c3", 3)
	assert mistake["average_loss_cp"] == 200

	again = wait(client, client.post(f"{BASE}/players/{ME}/analysis").json())
	assert again["analysis_result"]["games"] == 0, "checked games are not checked again"
	assert evaluator.calls == calls


def test_engine_check_needs_an_engine_and_an_import(setup: Any) -> None:
	client, transport, _ = setup
	assert client.post(f"{BASE}/players/{ME}/analysis").status_code == 404
	serve_months(transport, {"2026/12": [game(1)]})
	run_import(client)
	client.app.state.runtime.my_games.evaluator_factory = None
	response = client.post(f"{BASE}/players/{ME}/analysis")
	assert response.status_code == 503
	assert response.json()["error"]["code"] == "engine_unavailable"


def test_one_job_at_a_time_and_cancel(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, {"2026/12": [game(1)]})
	run_import(client)
	release = threading.Event()

	@contextmanager
	def slow_factory() -> Iterator[PositionEvaluator]:
		release.wait(JOB_TIMEOUT_SECONDS)
		yield FakeEvaluator({})

	client.app.state.runtime.my_games.evaluator_factory = slow_factory
	job = client.post(f"{BASE}/players/{ME}/analysis").json()
	busy = client.post(f"{BASE}/imports", json={"username": ME})
	assert busy.status_code == 409
	assert busy.json()["error"]["code"] == "job_running"
	assert client.delete(f"{BASE}/players/{ME}").status_code == 409
	assert client.get(f"{BASE}/jobs/current").json()["job"]["id"] == job["id"]
	cancelled = client.post(f"{BASE}/jobs/{job['id']}/cancel").json()
	assert cancelled["message"] == "Stopping"
	release.set()
	finished = wait(client, cancelled)
	assert finished["status"] == "cancelled"
	assert finished["analysis_result"]["analysed"] == 0
	assert client.get(f"{BASE}/jobs/999").status_code == 404


def test_delete_player(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, standard_months())
	run_import(client, count=100, time_class="all", rated_only=False)
	response = client.delete(f"{BASE}/players/Test_Player")
	assert response.json() == {"deleted_games": 10}
	assert client.get(f"{BASE}/players").json() == []
	assert client.get(f"{BASE}/players/{ME}/report").status_code == 404
	# The cached responses went too: the next import downloads again without validators.
	transport.requests.clear()
	serve_months(transport, standard_months())
	run_import(client)
	assert all("If-None-Match" not in headers for _, headers in transport.requests)


def test_reimport_revalidates_with_etags(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, standard_months())
	run_import(client)
	transport.requests.clear()
	run_import(client)
	month_requests = [headers for url, headers in transport.requests if "/games/2026/" in url]
	assert month_requests
	assert all("If-None-Match" in headers for headers in month_requests)


def test_report_for_unknown_player_is_404(setup: Any) -> None:
	client, _, _ = setup
	response = client.get(f"{BASE}/players/{ME}/report")
	assert response.status_code == 404
	assert response.json()["error"]["code"] == "player_not_imported"


def test_games_over_before_move_10_count_as_checked(setup: Any) -> None:
	client, transport, _ = setup
	fools_mate = ["f3", "e5", "g4", "Qh4#"]
	serve_months(
		transport, {"2026/12": [game(1, fools_mate, winner="black", loss_code="checkmated")]}
	)
	run_import(client)
	wait(client, client.post(f"{BASE}/players/{ME}/analysis").json())
	report = client.get(f"{BASE}/players/{ME}/report").json()
	(row,) = report["openings"]
	assert row["evaluation"]["checked"] == 1
	assert row["evaluation"]["average_cp"] is None
	assert report["analysis"]["checked"] == 1


def test_train_next_mixes_kinds(setup: Any) -> None:
	client, transport, _ = setup
	serve_months(transport, standard_months())
	run_import(client, count=100, time_class="blitz")
	wait(client, client.post(f"{BASE}/players/{ME}/analysis").json())
	kinds = [
		item["kind"] for item in client.get(f"{BASE}/players/{ME}/report").json()["train_next"]
	]
	assert sorted(set(kinds)) == ["deviation", "mistake"]
