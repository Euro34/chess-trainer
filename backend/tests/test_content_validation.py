"""Content validation: every rule the validator enforces, one test each."""

from pathlib import Path

import pytest

from app.modules.openings.content.catalog import CatalogLoad, load_catalog
from app.modules.openings.content.source_checks import moves_from_wikibooks_title
from app.modules.openings.content.stats import count_origins, provenances
from tests.content_tree import (
	AI,
	COURSE_ID,
	ITALIAN_TITLE,
	SOURCED,
	ContentTree,
	add_engine_move,
	default_quiz,
)


@pytest.fixture
def tree(tmp_path: Path) -> ContentTree:
	return ContentTree(tmp_path / "content")


def load(tree: ContentTree) -> CatalogLoad:
	return load_catalog(tree.write())


def error_messages(result: CatalogLoad) -> str:
	return "\n".join(str(issue) for issue in result.errors)


def assert_error(tree: ContentTree, *fragments: str) -> None:
	messages = error_messages(load(tree))
	for fragment in fragments:
		assert fragment in messages, f"{fragment!r} not in:\n{messages}"


# --- valid content -------------------------------------------------------------------------


def test_valid_content_loads_without_issues(tree: ContentTree) -> None:
	result = load(tree)
	assert result.issues == []
	course = result.catalog.courses[COURSE_ID]
	assert list(course.lines) == ["giuoco-piano", "two-knights"]
	assert course.lines["two-knights"].branch_ply == 6
	assert course.lines["giuoco-piano"].branch_ply is None
	assert result.catalog.line_count == 2


def test_graph_merges_shared_moves(tree: ContentTree) -> None:
	course = load(tree).catalog.courses[COURSE_ID]
	after_bc4 = course.lines["giuoco-piano"].played[4].key_after
	node = course.graph.node(after_bc4)
	assert node is not None
	assert {edge.san for edge in node.edges.values()} == {"Bc5", "Nf6"}
	assert {o.line_id for o in node.occurrences} == {"giuoco-piano", "two-knights"}


def test_transposition_meets_at_one_node(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["moves"] += ["Nf6", "d3"]
	tree.line("giuoco-piano")["move_sources"][1] = {
		"id": "wikibooks-chess-opening-theory",
		"locator": f"{ITALIAN_TITLE}/3...Bc5/4. c3/4...Nf6/5. d3",
		"up_to_ply": 9,
	}
	tree.line("two-knights")["moves"] += ["Bc5", "c3"]
	tree.line("two-knights")["move_sources"][1] = {
		"id": "wikibooks-chess-opening-theory",
		"locator": f"{ITALIAN_TITLE}/3...Nf6/4. d3/4...Bc5/5. c3",
		"up_to_ply": 9,
	}
	course = load(tree).catalog.courses[COURSE_ID]
	end_main = course.lines["giuoco-piano"].played[-1].key_after
	end_side = course.lines["two-knights"].played[-1].key_after
	assert end_main == end_side
	node = course.graph.node(end_main)
	assert node is not None
	assert {o.line_id for o in node.occurrences} == {"giuoco-piano", "two-knights"}


# --- moves ---------------------------------------------------------------------------------


def test_illegal_move(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["moves"][6] = "Ke3"
	assert_error(tree, "giuoco-piano.yaml", "ply 7 (Ke3): illegal move")


def test_non_canonical_san(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["moves"][2] = "Ngf3"
	assert_error(tree, "ply 3 is written 'Ngf3'; use 'Nf3'")


def test_illegal_move_in_refutation(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["mistakes"][0]["refutation"] = ["Kxf7", "Qxd8"]
	assert_error(tree, "mistakes[0].refutation: ply 9 (Qxd8): illegal move")


def test_missing_check_sign_in_refutation(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["mistakes"][0]["refutation"] = ["Kxf7", "Nxe5"]
	assert_error(tree, "write ply 9 as 'Nxe5+'")


# --- ids and structure ---------------------------------------------------------------------


def test_duplicate_line_id(tree: ContentTree) -> None:
	tree.line("two-knights")["id"] = "giuoco-piano"
	tree.line_file_names["two-knights"] = "two-knights"
	tree.course["line_order"] = ["giuoco-piano"]
	assert_error(tree, "duplicate line id 'giuoco-piano'")


def test_line_id_must_match_file_name(tree: ContentTree) -> None:
	tree.line_file_names["two-knights"] = "knights"
	assert_error(tree, "knights.yaml", "must match the file name")


def test_course_id_must_match_folder(tree: ContentTree) -> None:
	tree.course_dir_name = "other-folder"
	assert_error(tree, "must match the folder name")


def test_line_must_name_its_course(tree: ContentTree) -> None:
	tree.line("two-knights")["course_id"] = "another-course"
	assert_error(tree, "course_id 'another-course' must be 'italian-test'")


def test_unknown_parent(tree: ContentTree) -> None:
	tree.line("two-knights")["parent_line_id"] = "nowhere"
	assert_error(tree, "parent_line_id: unknown line 'nowhere'")


def test_side_line_must_branch_from_parent(tree: ContentTree) -> None:
	side = tree.line("two-knights")
	side["moves"] = tree.line("giuoco-piano")["moves"][:6]
	side["move_sources"] = [tree.line("giuoco-piano")["move_sources"][0]]
	assert_error(tree, "does not branch from 'giuoco-piano'")


def test_side_line_cannot_extend_past_parent(tree: ContentTree) -> None:
	side = tree.line("two-knights")
	side["moves"] = [*tree.line("giuoco-piano")["moves"], "Nf6"]
	side["move_sources"] = [
		{
			"id": "wikibooks-chess-opening-theory",
			"locator": f"{ITALIAN_TITLE}/3...Bc5/4. c3/4...Nf6",
			"up_to_ply": 8,
		}
	]
	assert_error(tree, "continues after the end of 'giuoco-piano'")


def test_parent_cycle(tree: ContentTree) -> None:
	third = dict(tree.line("two-knights"), id="third", parent_line_id="two-knights")
	third["moves"] = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6", "Ng5"]
	third["move_sources"] = [
		{
			"id": "wikibooks-chess-opening-theory",
			"locator": f"{ITALIAN_TITLE}/3...Nf6/4. Ng5",
			"up_to_ply": 7,
		}
	]
	tree.add_line(third)
	tree.line("two-knights")["parent_line_id"] = "third"
	assert_error(tree, "parent_line_id forms a cycle")


def test_main_line_cannot_have_parent(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["parent_line_id"] = "two-knights"
	assert_error(tree, "a main line has no parent_line_id")


def test_side_line_needs_parent(tree: ContentTree) -> None:
	del tree.line("two-knights")["parent_line_id"]
	assert_error(tree, "a side line needs parent_line_id")


def test_line_order_must_list_every_line_once(tree: ContentTree) -> None:
	tree.course["line_order"] = ["giuoco-piano", "giuoco-piano", "ghost"]
	assert_error(
		tree,
		"line_order lists 'giuoco-piano' more than once",
		"line_order: unknown line 'ghost'",
		"line_order is missing line 'two-knights'",
	)


def test_main_line_id_must_be_the_main_kind(tree: ContentTree) -> None:
	tree.course["main_line_id"] = "two-knights"
	assert_error(tree, "exactly one line, 'two-knights', must have kind 'main'")


def test_unknown_main_line_id(tree: ContentTree) -> None:
	tree.course["main_line_id"] = "ghost"
	assert_error(tree, "main_line_id: unknown line 'ghost'")


def test_unknown_keys_are_rejected(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["popularity"] = "53%"
	assert_error(tree, "popularity: Extra inputs are not permitted")


# --- move sources --------------------------------------------------------------------------


def test_missing_move_sources(tree: ContentTree) -> None:
	del tree.line("giuoco-piano")["move_sources"]
	assert_error(tree, "move_sources: Field required")


def test_sources_must_cover_the_final_move(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["move_sources"].pop()
	assert_error(tree, "the last source must cover the final move (ply 7)")


def test_up_to_ply_must_increase(tree: ContentTree) -> None:
	sources = tree.line("giuoco-piano")["move_sources"]
	sources.append(dict(sources[0]))
	assert_error(tree, "move_sources[2]: up_to_ply must increase")


def test_unknown_lichess_name(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["move_sources"][0]["locator"] = "C50 Italian Game: Made Up"
	assert_error(tree, "no opening named 'C50 Italian Game: Made Up'")


def test_lichess_entry_must_start_with_the_covered_moves(tree: ContentTree) -> None:
	source = tree.line("giuoco-piano")["move_sources"][0]
	source["locator"] = "C50 Italian Game"  # a 5-move row cannot cover 6 moves
	assert_error(tree, "no 'C50 Italian Game' entry starts with the first 6 moves")


def test_lichess_entry_may_continue_past_the_covered_moves(tree: ContentTree) -> None:
	# The "Giuoco Piano" row has 6 moves; covering only the first 5 is still supported.
	tree.line("giuoco-piano")["move_sources"][0]["up_to_ply"] = 5
	assert error_messages(load(tree)) == ""


def test_wikibooks_title_must_start_with_the_moves(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["move_sources"][1]["locator"] = f"{ITALIAN_TITLE}/3...Bc5/4. d3"
	assert_error(tree, "the page title does not start with the first 7 moves")


def test_wikibooks_title_may_continue_past_the_covered_moves(tree: ContentTree) -> None:
	source = tree.line("giuoco-piano")["move_sources"][1]
	source["locator"] = f"{source['locator']}/4...Nf6"
	assert error_messages(load(tree)) == ""


def test_engine_move_may_end_a_sourced_line(tree: ContentTree) -> None:
	add_engine_move(tree)
	assert error_messages(load(tree)) == ""


def test_engine_move_must_be_the_final_move_only(tree: ContentTree) -> None:
	add_engine_move(tree)
	sources = tree.line("giuoco-piano")["move_sources"]
	sources[1]["up_to_ply"] = 7
	sources[1]["locator"] = f"{ITALIAN_TITLE}/3...Bc5/4. c3"
	assert_error(tree, "an engine source may cover only the line's final move")


def test_engine_move_must_be_the_trained_sides(tree: ContentTree) -> None:
	add_engine_move(tree)
	line = tree.line("giuoco-piano")
	line["moves"].pop()
	line["move_sources"][1]["up_to_ply"] = 7
	line["move_sources"][1]["locator"] = f"{ITALIAN_TITLE}/3...Bc5/4. c3"
	line["move_sources"][2]["up_to_ply"] = 8
	assert_error(tree, "an engine move must be the trained side's move")


def test_engine_move_must_follow_a_sourced_line(tree: ContentTree) -> None:
	line = tree.line("giuoco-piano")
	line["move_sources"] = [{"id": "stockfish", "locator": "best move", "up_to_ply": 7}]
	assert_error(
		tree,
		"an engine move must follow a sourced line",
		"an engine source may cover only the line's final move",
	)


def test_engine_move_locator_is_fixed(tree: ContentTree) -> None:
	add_engine_move(tree)
	tree.line("giuoco-piano")["move_sources"][2]["locator"] = "Stockfish says so"
	assert_error(tree, "an engine source's locator must be 'best move'")


def test_unknown_move_source(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["move_sources"][1]["id"] = "my-memory"
	assert_error(tree, "move_sources[1]: unknown source 'my-memory'")


def test_explanation_only_source_cannot_source_moves(tree: ContentTree) -> None:
	tree.registry["sources"][1]["used_for"] = ["explanations"]
	assert_error(tree, "'wikibooks-chess-opening-theory' is not a source for moves")


@pytest.mark.parametrize(
	("title", "expected"),
	[
		(f"{ITALIAN_TITLE}/3...Bc5", ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5"]),
		("Chess Opening Theory/1. e4/1...e5/2.Nf3!?", ["e4", "e5", "Nf3"]),
		("Chess Opening Theory/1. e4/2...e5", None),
		("Chess Opening Theory/1...e4", None),
		("Chess Opening Theory/1. e4/1...e5/Nf3", None),
		("Some Other Book/1. e4", None),
	],
)
def test_wikibooks_title_parsing(title: str, expected: list[str] | None) -> None:
	assert moves_from_wikibooks_title(title) == expected


# --- provenance ----------------------------------------------------------------------------


def test_missing_provenance(tree: ContentTree) -> None:
	del tree.line("giuoco-piano")["notes"][0]["provenance"]
	assert_error(tree, "notes.0.provenance: Field required")


@pytest.mark.parametrize("field", ["source_id", "url", "retrieved_at"])
def test_sourced_text_needs_source_url_and_date(tree: ContentTree, field: str) -> None:
	provenance = dict(SOURCED)
	del provenance[field]
	tree.line("giuoco-piano")["summary"]["main_idea"]["provenance"] = provenance
	assert_error(tree, f"summary.main_idea.provenance.sourced.{field}: Field required")


def test_sourced_url_must_belong_to_the_source(tree: ContentTree) -> None:
	provenance = dict(SOURCED, url="https://example.com/page")
	tree.line("giuoco-piano")["notes"][0]["provenance"] = provenance
	assert_error(tree, "notes[0]: url is not a page of 'wikibooks-chess-opening-theory'")


def test_moves_only_source_cannot_source_text(tree: ContentTree) -> None:
	provenance = dict(
		SOURCED,
		source_id="lichess-chess-openings",
		url="https://github.com/lichess-org/chess-openings",
	)
	tree.line("giuoco-piano")["notes"][0]["provenance"] = provenance
	assert_error(tree, "'lichess-chess-openings' is not a source for explanations")


def test_ai_text_cannot_carry_a_source(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["notes"][0]["provenance"] = dict(AI, url=SOURCED["url"])
	assert_error(tree, "notes.0.provenance.ai.url: Extra inputs are not permitted")


@pytest.mark.parametrize("field", ["why_good", "main_idea"])
def test_summary_needs_why_good_and_main_idea(tree: ContentTree, field: str) -> None:
	del tree.line("giuoco-piano")["summary"][field]
	assert_error(tree, f"summary.{field}: Field required")


# --- mistakes ------------------------------------------------------------------------------


def test_mistake_that_is_a_course_move_in_the_same_position(tree: ContentTree) -> None:
	# Make the side line 3...Bc5 4. d3, so both lines share the position after 3...Bc5,
	# where the main line plays 4. c3. Listing 4. c3 as a mistake there must fail.
	side = tree.line("two-knights")
	side["moves"][5] = "Bc5"
	side["move_sources"] = [
		{
			"id": "wikibooks-chess-opening-theory",
			"locator": f"{ITALIAN_TITLE}/3...Bc5/4. d3",
			"up_to_ply": 7,
		}
	]
	side["mistakes"] = [
		{"ply": 7, "move": "c3", "title": "Wrong", "reason": "Test.", "provenance": AI}
	]
	assert_error(tree, "two-knights.yaml", "mistakes[0]: this is a course move in this position")


def test_mistake_cannot_be_the_lines_own_move(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["mistakes"][0]["move"] = "c3"
	tree.line("giuoco-piano")["mistakes"][0]["refutation"] = []
	assert_error(tree, "mistakes[0]: this is the line's own move")


def test_mistake_must_be_on_the_trained_sides_ply(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["mistakes"][0]["ply"] = 6
	assert_error(tree, "mistakes[0]: ply 6 is not the trained side's")


def test_mistake_must_be_legal(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["mistakes"][0]["move"] = "Bxf8"
	assert_error(tree, "mistakes[0]: ply 7 (Bxf8): illegal move")


def test_mistake_must_be_written_canonically(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["mistakes"][0]["move"] = "Bxf7"
	assert_error(tree, "mistakes[0]: write the move as 'Bxf7+'")


# --- notes and warnings --------------------------------------------------------------------


def test_note_past_the_last_move(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["notes"][0]["ply"] = 8
	assert_error(tree, "notes[0]: ply 8 is past the last move")


def test_trained_side_choice_is_a_warning(tree: ContentTree) -> None:
	other = dict(tree.line("two-knights"), id="giuoco-pianissimo", parent_line_id="giuoco-piano")
	other["moves"] = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "d3"]
	other["move_sources"] = [
		{
			"id": "wikibooks-chess-opening-theory",
			"locator": f"{ITALIAN_TITLE}/3...Bc5/4. d3",
			"up_to_ply": 7,
		}
	]
	tree.add_line(other)
	result = load(tree)
	assert result.errors == []
	assert len(result.warnings) == 1
	assert "several moves in one position: c3 (giuoco-piano), d3 (giuoco-pianissimo)" in str(
		result.warnings[0]
	)


def test_invalid_course_is_left_out_of_the_catalog(tree: ContentTree) -> None:
	tree.line("giuoco-piano")["moves"][6] = "Ke3"
	assert load(tree).catalog.courses == {}


def test_missing_registry_and_names(tmp_path: Path) -> None:
	(tmp_path / "openings").mkdir()
	messages = error_messages(load_catalog(tmp_path))
	assert "source registry not found" in messages
	assert "no opening-name TSV files found" in messages


def test_invalid_yaml_is_reported(tree: ContentTree) -> None:
	root = tree.write()
	path = root / "openings" / COURSE_ID / "lines" / "two-knights.yaml"
	path.write_text("moves: [e4, e5\n", encoding="utf-8")
	assert "invalid YAML" in error_messages(load_catalog(root))


# --- quizzes -------------------------------------------------------------------------------


def test_quiz_texts_are_counted_with_their_origin(tree: ContentTree) -> None:
	before = count_origins(provenances(load(tree).catalog.courses[COURSE_ID]))
	tree.line("giuoco-piano")["quiz"]["plan"]["why"]["provenance"] = AI
	after = count_origins(provenances(load(tree).catalog.courses[COURSE_ID]))
	assert after["ai"] - before["ai"] == 1
	assert before["sourced"] - after["sourced"] == 1


@pytest.mark.parametrize("arguable", [["space", "space"], ["development"]])
def test_quiz_advantage_listed_twice(tree: ContentTree, arguable: list[str]) -> None:
	data = default_quiz()
	data["advantages"]["arguable"] = arguable
	tree.line("giuoco-piano")["quiz"] = data
	assert_error(tree, "quiz.advantages: an advantage is listed twice")


def test_unknown_quiz_advantage(tree: ContentTree) -> None:
	data = default_quiz()
	data["advantages"]["correct"] = ["luck"]
	tree.line("giuoco-piano")["quiz"] = data
	assert_error(tree, "quiz.advantages.correct")


def test_quiz_plans_must_differ(tree: ContentTree) -> None:
	data = default_quiz()
	data["plan"]["wrong"][0] = "play D4."
	tree.line("giuoco-piano")["quiz"] = data
	assert_error(tree, "quiz.plan: two options are the same")


def test_quiz_needs_two_wrong_plans(tree: ContentTree) -> None:
	data = default_quiz()
	del data["plan"]["wrong"][0]
	tree.line("giuoco-piano")["quiz"] = data
	assert_error(tree, "quiz.plan.wrong")


def test_every_line_needs_a_quiz(tree: ContentTree) -> None:
	del tree.line("two-knights")["quiz"]
	assert_error(tree, "quiz: every line needs questions about its last position")


def test_a_line_that_ends_the_game_has_no_quiz(tree: ContentTree) -> None:
	moves = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Nd4", "Nxe5", "Qg5", "Nxf7", "Qxg2", "Rf1"]
	moves += ["Qxe4+", "Be2", "Nf3#"]
	locator = {"id": "wikibooks-chess-opening-theory", "locator": _wikibooks_locator(moves)}
	line = tree.line("two-knights")
	line["moves"] = moves
	line["move_sources"] = [{**locator, "up_to_ply": len(moves)}]
	assert_error(tree, "quiz: the line ends the game")
	del line["quiz"]
	assert load(tree).errors == []


def _wikibooks_locator(moves: list[str]) -> str:
	steps = [
		f"{index // 2 + 1}{'...' if index % 2 else '. '}{move}" for index, move in enumerate(moves)
	]
	return "/".join(["Chess Opening Theory", *steps])


@pytest.mark.parametrize(("correct", "arguable"), [(["none", "space"], []), (["space"], ["none"])])
def test_no_clear_advantage_stands_alone(
	tree: ContentTree, correct: list[str], arguable: list[str]
) -> None:
	question = tree.line("giuoco-piano")["quiz"]["advantages"]
	question |= {"correct": correct, "arguable": arguable}
	assert_error(tree, "'none' must be the only correct answer")


def test_no_clear_advantage_may_have_arguable_ones(tree: ContentTree) -> None:
	question = tree.line("giuoco-piano")["quiz"]["advantages"]
	question |= {"correct": ["none"], "arguable": ["space"]}
	assert load(tree).issues == []


def test_quiz_text_needs_a_registered_source(tree: ContentTree) -> None:
	data = default_quiz()
	data["plan"]["why"]["provenance"] = {**SOURCED, "source_id": "nobody"}
	tree.line("giuoco-piano")["quiz"] = data
	assert_error(tree, "quiz.plan.why: unknown source 'nobody'")
