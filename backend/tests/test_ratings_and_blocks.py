"""Ratings of random opening games, and the list of blocked replies, over HTTP."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.modules.progress.ratings import RatingRules, expected_score, rating_after
from tests.conftest import ClientFactory
from tests.play_helpers import AFTER_BC5, ITALIAN, key_after

RULES = RatingRules(par=1000, k_new=64, k=32, new_games=20)
PLAY = "/api/openings/play"
RATINGS = "/api/progress/ratings"


# --- the formula ---------------------------------------------------------------------------


def test_the_expected_score_depends_on_the_rating() -> None:
	assert expected_score(1000, RULES) == 0.5
	assert expected_score(1400, RULES) == pytest.approx(10 / 11)


@pytest.mark.parametrize(
	("rating", "games", "score", "after"),
	[
		(1100, 0, 1.0, 1123),
		(1100, 0, 0.0, 1059),
		(1100, 19, 1.0, 1123),
		# After the first games a rating moves half as fast.
		(1100, 20, 1.0, 1112),
		(1000, 0, 0.5, 1000),
		(110, 0, 0.0, 110),
		(100, 0, 0.0, 100),
	],
)
def test_the_rating_after_a_game(rating: int, games: int, score: float, after: int) -> None:
	assert rating_after(rating, games, score, RULES) == after


# --- rated games ---------------------------------------------------------------------------


@pytest.fixture
def client(make_client: ClientFactory) -> TestClient:
	"""An app without an engine: only games within theory can be scored."""
	return make_client()


def rated_game(client: TestClient, **changes: Any) -> dict[str, Any]:
	body = {
		"side": "white",
		"mode": "rated",
		"seed": 7,
		"surprise": "never",
		"moves": ITALIAN,
		"start_rating": 1200,
	}
	body.update(changes)
	response = client.post(f"{PLAY}/rated-games", json=body)
	return {"status": response.status_code, **response.json()}


def test_a_rated_game_changes_the_rating_once(client: TestClient) -> None:
	first = rated_game(client)
	assert (first["rated"], first["score"]) == (True, 1.0)
	assert (first["rating_before"], first["games"]) == (1200, 1)
	assert first["rating_after"] > 1200
	# The same game again: the same answer, and nothing is counted twice.
	assert rated_game(client) == first

	second = rated_game(client, seed=8, start_rating=2000)
	assert (second["rating_before"], second["games"]) == (first["rating_after"], 2)

	(rating,) = client.get(RATINGS).json()
	assert (rating["item_type"], rating["item_id"]) == ("random_opening", "white")
	assert (rating["start_rating"], rating["games"]) == (1200, 2)
	assert [point["rating"] for point in rating["history"]] == [
		first["rating_after"],
		second["rating_after"],
	]
	assert rating["rating"] == second["rating_after"]


def test_the_first_rated_game_needs_a_start_rating(client: TestClient) -> None:
	answer = rated_game(client, start_rating=None)
	assert (answer["status"], answer["error"]["code"]) == (409, "start_rating_needed")


def test_a_game_the_engine_cannot_judge_is_not_rated(client: TestClient) -> None:
	answer = rated_game(client, moves=["a2a3"])
	assert (answer["status"], answer["rated"], answer["rating_after"]) == (200, False, None)
	assert client.get(RATINGS).json() == []


@pytest.mark.parametrize(
	("changes", "code"),
	[({"mode": "training"}, "not_rated"), ({"moves": AFTER_BC5}, "game_not_finished")],
)
def test_only_finished_rated_games_count(
	client: TestClient, changes: dict[str, Any], code: str
) -> None:
	answer = rated_game(client, **changes)
	assert (answer["status"], answer["error"]["code"]) == (409, code)


def test_reset_clears_ratings_and_keeps_blocks(client: TestClient) -> None:
	rated_game(client)
	client.post(f"{PLAY}/blocks", json={"side": "white", "opening": "Sicilian Defense"})
	assert client.delete("/api/progress").json()["deleted_rated_games"] == 1
	assert client.get(RATINGS).json() == []
	assert len(client.get(f"{PLAY}/blocks").json()) == 1


# --- blocked replies -----------------------------------------------------------------------


def test_a_reply_is_blocked_and_allowed_again(client: TestClient) -> None:
	body = {"side": "white", "moves": ["e2e4", "e7e5", "g1f3"], "move": "b8c6"}
	block = client.post(f"{PLAY}/blocks", json=body).json()
	assert [move["san"] for move in block["moves"]] == ["e4", "e5", "Nf3"]
	assert block["move"]["san"] == "Nc6"
	assert block["position_key"] == key_after(body["moves"])  # type: ignore[arg-type]
	# Another move order to the same position is the same block.
	again = client.post(f"{PLAY}/blocks", json={**body, "moves": ["g1f3", "e7e5", "e2e4"]}).json()
	assert again == block
	assert client.get(f"{PLAY}/blocks").json() == [block]

	assert client.delete(f"{PLAY}/blocks/{block['id']}").status_code == 204
	assert client.get(f"{PLAY}/blocks").json() == []
	missing = client.delete(f"{PLAY}/blocks/{block['id']}")
	assert (missing.status_code, missing.json()["error"]["code"]) == (404, "block_not_found")


def test_an_opening_is_found_and_blocked_by_name(client: TestClient) -> None:
	names = client.get(f"{PLAY}/opening-names", params={"q": "game italian"}).json()
	assert names[0] == "Italian Game"
	assert "Italian Game: Giuoco Piano" in names
	block = client.post(f"{PLAY}/blocks", json={"side": "black", "opening": names[0]}).json()
	assert (block["side"], block["opening"], block["move"]) == ("black", "Italian Game", None)


@pytest.mark.parametrize(
	("body", "status", "code"),
	[
		({"opening": "No Such Opening"}, 404, "opening_not_found"),
		({}, 422, "nothing_to_block"),
		({"moves": [], "move": "e2e4"}, 409, "wrong_turn"),
		({"moves": ["e2e4"], "move": "e2e4"}, 422, "illegal_move"),
	],
)
def test_what_cannot_be_blocked(
	client: TestClient, body: dict[str, Any], status: int, code: str
) -> None:
	answer = client.post(f"{PLAY}/blocks", json={"side": "white", **body})
	assert (answer.status_code, answer.json()["error"]["code"]) == (status, code)
