"""Naming played games from the opening table and tracing them through courses."""

from collections.abc import Sequence
from pathlib import Path

import chess
import pytest

from app.chess_core.positions import replay
from app.modules.openings.content.catalog import load_catalog
from app.modules.openings.content.opening_names import NamedOpening, OpeningNames
from app.modules.openings.game_lookup import GameDescription, GameLookup
from tests.content_tree import COURSE_ID, ContentTree


@pytest.fixture
def lookup(tmp_path: Path) -> GameLookup:
	loaded = load_catalog(ContentTree(tmp_path / "content").write())
	assert not loaded.errors
	return GameLookup(loaded.catalog)


def uci(sans: Sequence[str]) -> list[str]:
	board = chess.Board()
	moves = []
	for san in sans:
		move = board.parse_san(san)
		moves.append(move.uci())
		board.push(move)
	return moves


def describe(lookup: GameLookup, sans: Sequence[str], side: str = "white") -> GameDescription:
	return lookup.describe(uci(sans), side)  # type: ignore[arg-type]


def test_deepest_named_position_wins(lookup: GameLookup) -> None:
	result = describe(lookup, ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "c3", "Nf6"])
	assert result.opening is not None
	assert (result.opening.name, result.opening.eco, result.opening.ply) == (
		"Italian Game: Giuoco Piano",
		"C50",
		6,
	)


def test_transpositions_get_the_same_name(lookup: GameLookup) -> None:
	result = describe(lookup, ["Nf3", "Nc6", "e4", "e5", "Bc4", "Bc5"])
	assert result.opening is not None
	assert result.opening.name == "Italian Game: Giuoco Piano"


def test_unknown_openings_have_no_name(lookup: GameLookup) -> None:
	assert describe(lookup, ["a3", "h6"]).opening is None


def test_illegal_moves_raise(lookup: GameLookup) -> None:
	with pytest.raises(ValueError, match="illegal"):
		lookup.describe(["e2e5"], "white")


def test_no_trace_before_the_course_starts(lookup: GameLookup) -> None:
	assert describe(lookup, ["e4", "c5", "Nf3"]).traces == ()
	# 3.Bb5 never reaches the position after 3.Bc4 where the course starts.
	assert describe(lookup, ["e4", "e5", "Nf3", "Nc6", "Bb5"]).traces == ()


def test_courses_of_the_other_colour_are_ignored(lookup: GameLookup) -> None:
	assert describe(lookup, ["e4", "e5", "Nf3", "Nc6", "Bc4", "Be7"], side="black").traces == ()


def test_my_deviation(lookup: GameLookup) -> None:
	(trace,) = describe(lookup, ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "d3"]).traces
	assert trace.course_id == COURSE_ID
	assert (trace.entered_ply, trace.outcome, trace.left_ply, trace.left_by) == (5, "left", 7, "me")
	assert trace.played is not None
	assert trace.played.san == "d3"
	assert [move.san for move in trace.course_moves] == ["c3"]
	assert trace.line_id == "giuoco-piano"
	assert trace.fen_before is not None
	assert trace.fen_before.startswith("r1bqk1nr/pppp1ppp/2n5/2b1p3/2B1P3/5N2")


def test_opponent_deviation(lookup: GameLookup) -> None:
	(trace,) = describe(lookup, ["e4", "e5", "Nf3", "Nc6", "Bc4", "Be7"]).traces
	assert (trace.left_ply, trace.left_by) == (6, "opponent")
	assert [move.san for move in trace.course_moves] == ["Bc5", "Nf6"]
	assert trace.line_id == "giuoco-piano"


def test_following_the_line_to_its_end(lookup: GameLookup) -> None:
	(trace,) = describe(lookup, ["e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6", "d3", "Be7"]).traces
	assert (trace.outcome, trace.left_by) == ("line_end", None)


def test_game_ending_inside_the_course(lookup: GameLookup) -> None:
	(trace,) = describe(lookup, ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5"]).traces
	assert trace.outcome == "game_end"


def test_entering_by_transposition(lookup: GameLookup) -> None:
	(trace,) = describe(lookup, ["Nf3", "Nc6", "e4", "e5", "Bc4", "Bc5", "d3"]).traces
	assert (trace.entered_ply, trace.left_ply, trace.left_by) == (5, 7, "me")


def test_course_openings_name_the_start_position(lookup: GameLookup) -> None:
	(course,) = lookup.course_openings()
	assert (course.course_id, course.side, course.opening_name) == (
		COURSE_ID,
		"white",
		"Italian Game",
	)


def test_first_moves_of_a_name_are_the_shortest() -> None:
	short = NamedOpening("A00", "Test Opening", ("e4",))
	long = NamedOpening("A00", "Test Opening", ("d4", "d5", "e4"))
	names = OpeningNames([(opening, replay(opening.moves)) for opening in (long, short)])
	assert names.first_moves("Test Opening") == ("e4",)
	assert names.first_moves("Missing") is None
