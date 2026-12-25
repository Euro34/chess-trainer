"""Trap files: what the validator accepts, and how the traps are found again."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from app.modules.openings.content.catalog import load_catalog
from tests.content_tree import ContentTree, scholars_mate

type Change = Callable[[dict[str, Any]], None]


def errors_after(tmp_path: Path, change: Change) -> list[str]:
	tree = ContentTree(tmp_path / "content")
	trap = scholars_mate()
	change(trap)
	tree.traps.append(trap)
	return [str(issue) for issue in load_catalog(tree.write()).errors]


def test_a_valid_trap_is_found_by_position(tmp_path: Path) -> None:
	tree = ContentTree(tmp_path / "content")
	tree.traps.append(scholars_mate())
	result = load_catalog(tree.write())
	assert not result.errors
	book = result.catalog.traps
	trap = book.traps["scholars-mate"]
	assert trap.file.fall_share == pytest.approx(0.4)
	assert book.set_at("black", trap.key) is trap
	assert book.set_at("white", trap.key) is None
	# White sets it, so only White's moves are listed.
	own = [book.next_moves("black", move.key_before) for move in trap.played]
	assert [[move.uci() for _, move in moves] for moves in own] == [
		["e2e4"],
		[],
		["d1h5"],
		[],
		["f1c4"],
	]


def test_a_course_needs_a_trap_or_a_reason(tmp_path: Path) -> None:
	tree = ContentTree(tmp_path / "content")
	assert load_catalog(tree.write()).errors == []
	del tree.course["no_trap_reason"]
	assert "no trap passes through this opening" in str(load_catalog(tree.write()).errors)
	# A trap against the other side does not help; one against White after 3.Bc4 does.
	tree.traps.append(scholars_mate())
	assert "no trap passes through this opening" in str(load_catalog(tree.write()).errors)
	tree.traps.append(_blackburne())
	assert load_catalog(tree.write()).errors == []
	tree.course["no_trap_reason"] = "Nothing found."
	assert "no_trap_reason is out of date" in str(load_catalog(tree.write()).errors)


def _blackburne() -> dict[str, Any]:
	"""A trap against White after 3.Bc4. Invented numbers."""
	trap = scholars_mate()
	moves = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Nd4"]
	trap |= {"id": "blackburne", "name": "Blackburne", "against": "white", "moves": moves}
	trap["move_sources"] = [
		{"id": "lichess-opening-explorer", "locator": " ".join(moves), "up_to_ply": 6}
	]
	trap["mistakes"][0] |= {"move": "Nxe5", "refutation": ["Qg5"]}
	trap["answer"] |= {"move": "Nxd4"}
	return trap


def _set(path: str, value: object) -> Change:
	"""Change one field, e.g. `mistakes.0.move`."""

	def change(trap: dict[str, Any]) -> None:
		*parents, last = path.split(".")
		target: Any = trap
		for step in parents:
			target = target[int(step)] if step.isdigit() else target[step]
		target[last] = value

	return change


def _user_moves_last(trap: dict[str, Any]) -> None:
	trap["against"] = "white"


def _listed_twice(trap: dict[str, Any]) -> None:
	trap["mistakes"].append(dict(trap["mistakes"][0], share=0.1))


@pytest.mark.parametrize(
	("change", "message"),
	[
		(_set("move_sources.0.locator", "e4 e5"), "locator must be"),
		(_set("move_sources.0.up_to_ply", 3), "the last source must cover the final move"),
		(_set("moves", ["e4", "e5", "Qh6"]), "moves: ply 3"),
		(_user_moves_last, "the last move must be the opponent's"),
		(_set("mistakes.0.move", "Nf5"), "mistakes[0]: ply 6"),
		(_set("mistakes.0.refutation", ["Qxf7"]), "write ply 7 as 'Qxf7#'"),
		(_set("mistakes.0.refutation", ["Qxa7"]), "mistakes[0].refutation"),
		(_listed_twice, "listed twice"),
		(_set("answer.move", "Nf6"), "this move is listed as a mistake"),
		(_set("popularity.url", "https://example.org/"), "popularity: url is not a page"),
		(_set("popularity.source_id", "stockfish"), "is not a source for popularity"),
		(_set("mistakes.0.share", 0), "share"),
	],
)
def test_a_wrong_trap_is_an_error(tmp_path: Path, change: Change, message: str) -> None:
	assert any(message in error for error in errors_after(tmp_path, change))


def test_a_course_move_is_never_a_fall(tmp_path: Path) -> None:
	tree = ContentTree(tmp_path / "content")
	trap = scholars_mate()
	# 1.e4 e5 2.Nf3 as a "trap" that 2...Nc6, a move of the Black course, falls into.
	trap.update(moves=["e4", "e5", "Nf3"])
	trap["move_sources"] = [
		{"id": "lichess-opening-explorer", "locator": "e4 e5 Nf3", "up_to_ply": 3}
	]
	trap["mistakes"][0].update(move="Nc6", refutation=[])
	trap["answer"]["move"] = "Nf6"
	tree.traps.append(trap)
	tree.course["side"] = "black"
	tree.line("giuoco-piano")["mistakes"] = []
	errors = [str(issue) for issue in load_catalog(tree.write()).errors]
	assert any("'italian-test' plays this move" in error for error in errors)


def test_two_traps_cannot_end_in_the_same_position(tmp_path: Path) -> None:
	tree = ContentTree(tmp_path / "content")
	tree.traps += [scholars_mate(), {**scholars_mate(), "id": "scholars-mate-again"}]
	errors = [str(issue) for issue in load_catalog(tree.write()).errors]
	assert any("same position" in error for error in errors)
