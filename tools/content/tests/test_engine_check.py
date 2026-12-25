"""Engine check with a fake engine: which moves are checked, flags and caching."""

from pathlib import Path

import chess
import pytest
from tests.content_tree import COURSE_ID, ContentTree, add_engine_move, scholars_mate

from app.chess_core.engine import MoveAssessment, SearchSettings
from app.modules.openings.content.catalog import load_catalog
from app.modules.openings.content.validator import Course
from tools.content.engine_check import (
	DEFAULT_THRESHOLD_CP,
	check_course,
	check_traps,
	write_report,
)
from tools.content.http import JsonCache

BEST_CP = 30
BLUNDER_LOSS = 300
SMALL_LOSS = 10


ENGINE_IDS = frozenset({"stockfish"})


class FakeAssessor:
	"""Every move loses SMALL_LOSS cp, except moves listed in `losses`."""

	name = "FakeFish 1"
	settings = SearchSettings(nodes=1000, time_limit_seconds=1.0)

	def __init__(
		self,
		losses: dict[str, int] | None = None,
		complete: bool = True,
		agrees: bool = False,
	) -> None:
		self.losses = losses or {}
		self.complete = complete
		# True: the engine's best move is always the move being assessed.
		self.agrees = agrees
		self.calls = 0

	def assess_move(self, board: chess.Board, move: chess.Move) -> MoveAssessment:
		self.calls += 1
		loss = self.losses.get(board.san(move), SMALL_LOSS)
		return MoveAssessment(
			best_move=move if self.agrees else next(iter(board.legal_moves)),
			best_score_cp=BEST_CP,
			best_mate=None,
			move_score_cp=BEST_CP - loss,
			move_mate=None,
			depth=12,
			complete=self.complete,
		)


@pytest.fixture
def course(tmp_path: Path) -> Course:
	result = load_catalog(ContentTree(tmp_path / "content").write())
	assert not result.errors
	return result.catalog.courses[COURSE_ID]


def test_checks_trained_moves_mistakes_and_refutations(course: Course, tmp_path: Path) -> None:
	checks = check_course(course, FakeAssessor(), JsonCache(tmp_path / "cache"))
	kinds = [(check.line_id, check.kind, check.san) for check in checks]
	# White's moves in both lines, the listed mistake and Black's punishing reply.
	assert ("giuoco-piano", "mistake", "Bxf7+") in kinds
	assert ("giuoco-piano", "refutation", "Kxf7") in kinds
	assert sum(kind == "line_move" for _, kind, _ in kinds) == 8
	assert not any(san in {"e5", "Nc6", "Bc5"} for _, kind, san in kinds if kind == "line_move")


def test_flags_losing_line_move_and_harmless_mistake(course: Course, tmp_path: Path) -> None:
	checks = check_course(course, FakeAssessor({"c3": BLUNDER_LOSS}), JsonCache(tmp_path))
	flags = {(check.kind, check.san): check.flag for check in checks}
	assert flags[("line_move", "c3")] is not None
	assert flags[("mistake", "Bxf7+")] is not None  # loses only SMALL_LOSS
	assert flags[("line_move", "Nf3")] is None


def test_real_mistake_and_sound_refutation_are_not_flagged(course: Course, tmp_path: Path) -> None:
	checks = check_course(course, FakeAssessor({"Bxf7+": BLUNDER_LOSS}), JsonCache(tmp_path))
	flags = {(check.kind, check.san): check.flag for check in checks}
	assert flags[("mistake", "Bxf7+")] is None
	assert flags[("refutation", "Kxf7")] is None


def test_complete_results_are_cached(course: Course, tmp_path: Path) -> None:
	cache = JsonCache(tmp_path / "cache")
	first = FakeAssessor()
	check_course(course, first, cache)
	second = FakeAssessor()
	again = check_course(course, second, cache)
	assert first.calls > 0
	assert second.calls == 0
	assert all(check.complete for check in again)


def test_cut_off_results_are_flagged_and_not_cached(course: Course, tmp_path: Path) -> None:
	cache = JsonCache(tmp_path / "cache")
	checks = check_course(course, FakeAssessor(complete=False), cache)
	assert all(check.flag and "cut off" in check.flag for check in checks)
	assert not (tmp_path / "cache").exists()


def test_report_records_engine_settings(course: Course, tmp_path: Path) -> None:
	assessor = FakeAssessor({"c3": BLUNDER_LOSS})
	checks = check_course(course, assessor, JsonCache(tmp_path / "cache"))
	json_path, markdown_path = write_report(
		COURSE_ID, checks, assessor, DEFAULT_THRESHOLD_CP, tmp_path / "reports"
	)
	report = json_path.read_text()
	assert '"engine": "FakeFish 1"' in report
	assert '"nodes": 1000' in report
	assert "flagged for review" in markdown_path.read_text()


def _engine_course(tmp_path: Path) -> Course:
	tree = ContentTree(tmp_path / "engine-content")
	add_engine_move(tree)
	result = load_catalog(tree.write())
	assert not result.errors
	return result.catalog.courses[COURSE_ID]


def test_engine_move_is_checked_against_the_engines_best(tmp_path: Path) -> None:
	course = _engine_course(tmp_path)
	cache = JsonCache(tmp_path / "a")
	checks = check_course(course, FakeAssessor(), cache, engine_source_ids=ENGINE_IDS)
	engine_checks = [check for check in checks if check.kind == "engine_move"]
	assert [(check.line_id, check.san) for check in engine_checks] == [("giuoco-piano", "d3")]
	assert engine_checks[0].flag is not None
	assert "engine's best move is" in engine_checks[0].flag


def test_engine_move_that_is_the_best_is_not_flagged(tmp_path: Path) -> None:
	course = _engine_course(tmp_path)
	assessor = FakeAssessor(agrees=True)
	checks = check_course(course, assessor, JsonCache(tmp_path / "b"), engine_source_ids=ENGINE_IDS)
	assert not any(check.flag for check in checks if check.kind == "engine_move")


@pytest.mark.parametrize(
	("losses", "flagged"),
	[
		({"Nf6": 400}, set()),
		({"Nf6": 149}, {"trap_fall"}),
		({"Nf6": 400, "Bc4": 151}, {"trap_move"}),
		({"Nf6": 400, "g6": 81}, {"trap_answer"}),
		({"Nf6": 400, "Qxf7#": 81}, {"refutation"}),
	],
)
def test_traps_are_checked(tmp_path: Path, losses: dict[str, int], flagged: set[str]) -> None:
	tree = ContentTree(tmp_path / "content")
	tree.traps.append(scholars_mate())
	traps = load_catalog(tree.write()).catalog.traps.traps.values()
	checks = check_traps(traps, FakeAssessor(losses), JsonCache(tmp_path / "cache"))
	assert {check.kind for check in checks} == {
		"trap_move",
		"trap_answer",
		"trap_fall",
		"refutation",
	}
	assert {check.kind for check in checks if check.flag} == flagged
