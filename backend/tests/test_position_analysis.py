"""Free analysis: any position and move of either side against theory and the engine."""

import pytest

from app.core.errors import AppError
from app.modules.openings.content.catalog import Catalog
from app.modules.openings.play_schemas import AnalysisRequest, MoveCheckRequest
from app.modules.openings.position_analysis import PositionAnalyst
from tests.conftest import CatalogFactory, ClientFactory
from tests.content_tree import ContentTree, scholars_mate
from tests.play_helpers import (
	AFTER_BC5,
	ITALIAN,
	FakeEngine,
	context,
	two_courses,
)

SCHOLARS_MATE = ["e2e4", "e7e5", "d1h5", "b8c6", "f1c4"]


def courses_and_trap(tree: ContentTree) -> None:
	"""White courses, one for Black (1.d4 d5 2.c4), and a trap against Black."""
	two_courses(tree)
	tree.other_courses[0][0]["side"] = "black"
	tree.traps.append(scholars_mate())


@pytest.fixture
def catalog(make_catalog: CatalogFactory) -> Catalog:
	return make_catalog(courses_and_trap)


def analyst(catalog: Catalog, engine: FakeEngine | None = None) -> PositionAnalyst:
	return PositionAnalyst(context(catalog, engine))


def theory_request(moves: list[str]) -> AnalysisRequest:
	return AnalysisRequest(side="white", moves=moves)


def check(moves: list[str]) -> MoveCheckRequest:
	return MoveCheckRequest(side="white", moves=moves)


def test_theory_covers_the_courses_of_both_sides(catalog: Catalog) -> None:
	theory = analyst(catalog).theory(theory_request([]))
	courses = {known.move.san: [c.id for c in known.courses] for known in theory.moves}
	assert courses["e4"] == ["italian-test"]
	assert courses["d4"] == ["gambit-test"]
	assert (theory.opening, theory.notes, theory.trap) == (None, [], None)


def test_the_note_belongs_to_the_last_move(catalog: Catalog) -> None:
	theory = analyst(catalog).theory(theory_request(ITALIAN))
	assert theory.opening is not None
	assert [(note.course.id, note.note.text) for note in theory.notes] == [
		("italian-test", "Prepares d4.")
	]
	assert analyst(catalog).theory(theory_request(AFTER_BC5)).notes == []


def test_a_trap_is_named_when_it_has_been_set(catalog: Catalog) -> None:
	trap = analyst(catalog).theory(theory_request(SCHOLARS_MATE)).trap
	assert trap is not None
	assert trap.answer_move.san


def test_a_listed_mistake_is_not_offered_as_theory(catalog: Catalog) -> None:
	service = analyst(catalog, FakeEngine())
	falls = [*SCHOLARS_MATE, "g8f6"]
	checked = service.check_last_move(check(falls))
	assert checked.verdict == "mistake"
	assert checked.mistake is not None
	assert "Nf6" not in [known.move.san for known in checked.theory_moves]
	offered = service.theory(theory_request(SCHOLARS_MATE)).moves
	assert "Nf6" not in [known.move.san for known in offered]


@pytest.mark.parametrize(
	("moves", "verdict"),
	[
		(["e2e4"], "theory"),
		# Black's move, from a White course.
		(["e2e4", "e7e5"], "theory"),
		(["e2e4", "h7h6"], "good"),
		(["h2h4"], "mistake"),
	],
)
def test_the_moves_of_both_sides_are_judged(
	catalog: Catalog, moves: list[str], verdict: str
) -> None:
	engine = FakeEngine(losses={"h2h4": 90})
	checked = analyst(catalog, engine).check_last_move(check(moves))
	assert checked.verdict == verdict
	assert checked.ply == len(moves)
	assert checked.engine is not None


def test_without_the_engine_only_theory_is_judged(catalog: Catalog) -> None:
	service = analyst(catalog)
	assert service.check_last_move(check(["e2e4"])).verdict == "theory"
	assert service.check_last_move(check(["h2h4"])).verdict == "unknown"


def test_an_illegal_move_is_refused(catalog: Catalog) -> None:
	with pytest.raises(AppError) as raised:
		analyst(catalog).theory(theory_request(["e2e4", "e2e4"]))
	assert raised.value.details == {"ply": 2, "move": "e2e4"}


def test_the_routes(make_client: ClientFactory) -> None:
	client = make_client()
	theory = client.post("/api/openings/analysis/theory", json={"side": "white", "moves": ["e2e4"]})
	assert theory.status_code == 200
	assert theory.json()["trap"] is None
	checked = client.post("/api/openings/analysis/move", json={"side": "white", "moves": ["e2e4"]})
	assert checked.status_code == 200
	assert checked.json()["move"] == {"uci": "e2e4", "san": "e4"}
	empty = client.post("/api/openings/analysis/move", json={"side": "white", "moves": []})
	assert empty.status_code == 422
