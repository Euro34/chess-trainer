"""The openings API over HTTP: routes, response shapes and the shared error format."""

from typing import Any

from tests.conftest import ClientFactory
from tests.content_tree import COURSE_ID

JUDGE = "/api/openings/judge-move"


def judge_body(moves: list[str], move: str, **changes: Any) -> dict[str, Any]:
	body: dict[str, Any] = {
		"course_id": COURSE_ID,
		"line_id": "giuoco-piano",
		"mode": "practice",
		"moves": moves,
		"move": move,
	}
	body.update(changes)
	return body


def assert_error(response: Any, status: int, code: str) -> None:
	assert response.status_code == status
	assert response.json()["error"]["code"] == code


def test_lists_courses(make_client: ClientFactory) -> None:
	courses = make_client().get("/api/openings/courses").json()
	assert courses == [
		{
			"id": COURSE_ID,
			"name": "Italian Game (test)",
			"side": "white",
			"eco_codes": ["C50"],
			"main_line_id": "giuoco-piano",
			"line_count": 2,
		}
	]


def test_course_detail_lists_lines_in_order(make_client: ClientFactory) -> None:
	course = make_client().get(f"/api/openings/courses/{COURSE_ID}").json()
	assert [line["id"] for line in course["lines"]] == ["giuoco-piano", "two-knights"]
	side = course["lines"][1]
	assert side["parent_line_id"] == "giuoco-piano"
	assert side["branch_ply"] == 6
	assert side["branch_move"] == {"uci": "g8f6", "san": "Nf6"}
	assert course["lines"][0]["branch_move"] is None
	assert course["summary"]["provenance"] == {"origin": "ai"}
	# Both lines share 1.e4 e5 2.Nf3 Nc6 3.Bc4: the course starts there.
	assert course["start_fen"] == (
		"r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3"
	)


def test_line_detail_has_moves_notes_and_sourced_texts(make_client: ClientFactory) -> None:
	line = make_client().get(f"/api/openings/courses/{COURSE_ID}/lines/giuoco-piano").json()
	assert [move["san"] for move in line["moves"]][:3] == ["e4", "e5", "Nf3"]
	assert line["moves"][0]["uci"] == "e2e4"
	assert line["side"] == "white"
	assert line["notes"][0]["ply"] == 7
	provenance = line["notes"][0]["provenance"]
	assert provenance["origin"] == "sourced"
	assert provenance["source_name"] == "Wikibooks: Chess Opening Theory"
	assert line["summary"]["plans"] is None
	assert "mistakes" not in line


def test_unknown_course_and_line_use_the_error_format(make_client: ClientFactory) -> None:
	client = make_client()
	assert_error(client.get("/api/openings/courses/nope"), 404, "course_not_found")
	assert_error(client.get(f"/api/openings/courses/{COURSE_ID}/lines/nope"), 404, "line_not_found")


def test_judge_expected_move_over_http(make_client: ClientFactory) -> None:
	answer = make_client().post(JUDGE, json=judge_body([], "e2e4")).json()
	assert answer["result"] == "expected"
	assert answer["progress"]["opponent_reply"]["move"] == {"uci": "e7e5", "san": "e5"}


def test_judge_without_engine_answers_unknown(make_client: ClientFactory) -> None:
	client = make_client()
	answer = client.post(JUDGE, json=judge_body(["e2e4", "e7e5"], "d2d4")).json()
	assert answer["result"] == "unknown"
	assert answer["counts_as_mistake"] is False


def test_judge_rejects_malformed_moves(make_client: ClientFactory) -> None:
	client = make_client()
	response = client.post(JUDGE, json=judge_body(["e2e4"], "Nf3"))
	assert_error(response, 422, "validation_error")


def test_judge_rejects_unknown_mode(make_client: ClientFactory) -> None:
	client = make_client()
	assert_error(
		client.post(JUDGE, json=judge_body([], "e2e4", mode="blitz")), 422, "validation_error"
	)


def test_judge_reports_illegal_moves(make_client: ClientFactory) -> None:
	client = make_client()
	response = client.post(JUDGE, json=judge_body([], "e2e5"))
	assert_error(response, 422, "illegal_move")
	assert response.json()["error"]["details"] == {"ply": 1, "move": "e2e5"}


def test_judge_reports_moves_off_the_line(make_client: ClientFactory) -> None:
	client = make_client()
	response = client.post(JUDGE, json=judge_body(["d2d4", "d7d5"], "c2c4"))
	assert_error(response, 409, "position_not_in_line")


def test_opponent_move_endpoint(make_client: ClientFactory) -> None:
	client = make_client()
	body = judge_body(["e2e4"], "e7e5")
	del body["move"]
	answer = client.post("/api/openings/opponent-move", json=body).json()
	assert answer["opponent_reply"]["move"]["san"] == "e5"
	assert answer["line_ply"] == 2
