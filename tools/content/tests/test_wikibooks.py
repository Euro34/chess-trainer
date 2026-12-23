"""Wikibooks page titles and permalinks."""

from tools.content.wikibooks import WikibooksPage, title_for_moves


def test_title_numbers_moves_and_strips_check_marks() -> None:
	assert title_for_moves(["e4", "e5", "Nf3", "Nc6", "Bc4", "Nd4", "Nxe5", "Qg5", "Bxf7+"]) == (
		"Chess Opening Theory/1. e4/1...e5/2. Nf3/2...Nc6/3. Bc4/3...Nd4/4. Nxe5/4...Qg5/5. Bxf7"
	)


def test_root_title_for_no_moves() -> None:
	assert title_for_moves([]) == "Chess Opening Theory"


def test_permalink_points_at_the_revision() -> None:
	page = WikibooksPage(
		title="Chess Opening Theory/1. e4",
		revision_id=42,
		revision_time="2026-01-01T00:00:00Z",
		retrieved_at="2026-01-02",
		wikitext="",
	)
	assert page.permalink == (
		"https://en.wikibooks.org/w/index.php?title=Chess_Opening_Theory%2F1._e4&oldid=42"
	)
