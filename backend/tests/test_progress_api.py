"""The progress API: attempts, FSRS scheduling, summary, review queue and reset."""

from dataclasses import dataclass, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fsrs import Scheduler

from app.core.clock import get_clock
from tests.conftest import ClientFactory
from tests.content_tree import COURSE_ID, ContentTree

ATTEMPTS = "/api/progress/attempts"
SUMMARY = "/api/progress/summary"
QUEUE = "/api/progress/review-queue"
MAIN = f"{COURSE_ID}/giuoco-piano"
SIDE = f"{COURSE_ID}/two-knights"
T0 = datetime(2026, 12, 23, 9, 0, tzinfo=UTC)


@dataclass
class FakeClock:
	now: datetime = T0

	def __call__(self) -> datetime:
		return self.now


type Client = tuple[TestClient, FakeClock]


@pytest.fixture
def client(make_client: ClientFactory) -> Client:
	"""A started app with a controllable clock and FSRS without random fuzz."""
	clock = FakeClock()
	test_client = make_client()
	app = cast(FastAPI, test_client.app)
	app.state.runtime = replace(app.state.runtime, scheduler=Scheduler(enable_fuzzing=False))
	app.dependency_overrides[get_clock] = lambda: clock
	return test_client, clock


def attempt(item_id: str = MAIN, **changes: Any) -> dict[str, Any]:
	body: dict[str, Any] = {
		"item_type": "opening_line",
		"item_id": item_id,
		"mode": "practice",
		"mistakes": 0,
		"hints_used": 0,
		"failed": False,
	}
	body.update(changes)
	return body


def post(client: TestClient, **changes: Any) -> dict[str, Any]:
	response = client.post(ATTEMPTS, json=attempt(**changes))
	assert response.status_code == 200, response.text
	return cast(dict[str, Any], response.json())


def test_a_clean_practice_is_rated_good_and_scheduled(client: Client) -> None:
	test_client, _ = client
	result = post(test_client)

	assert result["attempt"]["rating"] == "good"
	assert result["attempt"]["title"] == "Giuoco Piano"
	assert result["attempt"]["group_id"] == COURSE_ID
	progress = result["progress"]
	assert progress["status"] == "learning"
	assert progress["learned"] is False
	assert progress["attempts"] == 1
	# FSRS's second learning step is ten minutes.
	assert datetime.fromisoformat(progress["due"]) == T0 + timedelta(minutes=10)


def test_learn_is_recorded_but_does_not_schedule(client: Client) -> None:
	test_client, _ = client
	result = post(test_client, mode="learn", mistakes=4)

	assert result["attempt"]["rating"] is None
	assert result["progress"]["status"] == "new"
	assert result["progress"]["due"] is None
	assert test_client.get(QUEUE).json()["items"] == []


def test_mistakes_and_failure_map_to_ratings(client: Client) -> None:
	test_client, _ = client
	assert post(test_client, mistakes=2)["attempt"]["rating"] == "hard"
	assert post(test_client, hints_used=1)["attempt"]["rating"] == "hard"
	assert post(test_client, mistakes=3)["attempt"]["rating"] == "again"
	assert post(test_client, failed=True)["attempt"]["rating"] == "again"


def test_line_graduates_to_learned_then_comes_due(client: Client) -> None:
	test_client, clock = client
	post(test_client)
	clock.now = T0 + timedelta(minutes=10)
	assert test_client.get(QUEUE).json()["items"][0]["item_id"] == MAIN

	second = post(test_client, mode="review")["progress"]
	assert second["status"] == "learned"
	assert second["learned"] is True
	due = datetime.fromisoformat(second["due"])
	assert due - clock.now >= timedelta(days=1)

	queue = test_client.get(QUEUE).json()
	assert queue["items"] == []
	assert datetime.fromisoformat(queue["next_due_at"]) == due

	clock.now = due
	summary = test_client.get(SUMMARY).json()
	assert summary["due_count"] == 1
	# Still learned while a review is due.
	assert summary["learned_count"] == 1
	assert summary["items"][0]["status"] == "due"


def test_summary_lists_items_and_recent_attempts(client: Client) -> None:
	test_client, clock = client
	post(test_client, item_id=MAIN)
	clock.now = T0 + timedelta(minutes=1)
	post(test_client, item_id=SIDE, mode="learn")

	summary = test_client.get(SUMMARY).json()
	assert {item["item_id"] for item in summary["items"]} == {MAIN, SIDE}
	assert [entry["item_id"] for entry in summary["recent"]] == [SIDE, MAIN]
	by_id = {item["item_id"]: item for item in summary["items"]}
	assert by_id[MAIN]["last_rating"] == "good"
	assert by_id[SIDE]["last_rating"] is None
	assert by_id[SIDE]["status"] == "new"


def test_reset_removes_all_progress(client: Client) -> None:
	test_client, _ = client
	post(test_client)
	post(test_client, item_id=SIDE)

	response = test_client.delete("/api/progress")
	assert response.json() == {
		"deleted_attempts": 2,
		"deleted_reviews": 2,
		"deleted_rated_games": 0,
	}
	summary = test_client.get(SUMMARY).json()
	assert summary["items"] == []
	assert summary["recent"] == []


def test_unknown_item_is_a_404(client: Client) -> None:
	test_client, _ = client
	for body in (attempt(item_id=f"{COURSE_ID}/nope"), attempt(item_type="tactic")):
		response = test_client.post(ATTEMPTS, json=body)
		assert response.status_code == 404
		assert response.json()["error"]["code"] == "item_not_found"


@pytest.mark.parametrize(
	"changes",
	[{"mistakes": -1}, {"mode": "blitz"}, {"hints_used": 10_000}, {"item_id": ""}],
)
def test_invalid_attempts_are_rejected(client: Client, changes: dict[str, Any]) -> None:
	test_client, _ = client
	response = test_client.post(ATTEMPTS, json=attempt(**changes))
	assert response.status_code == 422
	assert response.json()["error"]["code"] == "validation_error"


def test_progress_of_removed_content_is_not_shown(
	make_client: ClientFactory, tmp_path: Path
) -> None:
	"""Progress for a line that left the content stays in the database but is not shown."""
	first = make_client()
	assert first.post(ATTEMPTS, json=attempt(item_id=SIDE)).status_code == 200

	tree = ContentTree(tmp_path / "content-without-side-line")
	del tree.lines["two-knights"]
	tree.course["line_order"].remove("two-knights")
	later = make_client(content_dir=tree.write())
	assert later.get(SUMMARY).json()["items"] == []
