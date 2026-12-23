"""GET /api/sources: the registry with licences, and sourced/AI counts."""

from tests.conftest import ClientFactory
from tests.content_tree import COURSE_ID


def test_sources_list_licences_and_counts(make_client: ClientFactory) -> None:
	body = make_client().get("/api/sources").json()

	ids = [source["id"] for source in body["sources"]]
	assert "lichess-chess-openings" in ids
	for source in body["sources"]:
		assert source["license"]
		assert source["license_url"].startswith("https://")

	[course] = body["courses"]
	assert course["course_id"] == COURSE_ID
	# Totals add up, and every sourced text cites a registered source.
	assert body["total_sourced"] == course["sourced"]
	assert body["total_ai"] == course["ai"]
	assert sum(source["sourced_text_count"] for source in body["sources"]) == course["sourced"]
	assert course["sourced"] + course["ai"] > 0
