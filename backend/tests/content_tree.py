"""Builds a small, valid content folder for tests. Tests change the dicts, then call write()."""

import copy
from pathlib import Path
from typing import Any

import yaml

COURSE_ID = "italian-test"
WIKIBOOKS = "https://en.wikibooks.org/w/index.php?title=Chess_Opening_Theory&oldid=1"
ITALIAN_TITLE = "Chess Opening Theory/1. e4/1...e5/2. Nf3/2...Nc6/3. Bc4"

TSV_ROWS = [
	("C50", "Italian Game", "1. e4 e5 2. Nf3 Nc6 3. Bc4"),
	("C50", "Italian Game: Giuoco Piano", "1. e4 e5 2. Nf3 Nc6 3. Bc4 Bc5"),
	("C55", "Italian Game: Two Knights Defense", "1. e4 e5 2. Nf3 Nc6 3. Bc4 Nf6"),
	("B20", "Sicilian Defense", "1. e4 c5"),
]

AI = {"origin": "ai"}
SOURCED = {
	"origin": "sourced",
	"source_id": "wikibooks-chess-opening-theory",
	"url": WIKIBOOKS,
	"retrieved_at": "2026-12-22",
}


def _summary() -> dict[str, Any]:
	return {
		"why_good": {"text": "White develops quickly.", "provenance": AI},
		"main_idea": {"text": "Build the centre with c3 and d4.", "provenance": SOURCED},
	}


def default_quiz() -> dict[str, Any]:
	return {
		"advantages": {"correct": ["development"], "why": {"text": "Test.", "provenance": AI}},
		"plan": {
			"correct": "Play d4.",
			"wrong": ["Trade queens.", "Attack with the h-pawn."],
			"why": {"text": "Test.", "provenance": SOURCED},
		},
	}


def default_registry() -> dict[str, Any]:
	return {
		"schema_version": 1,
		"sources": [
			{
				"id": "lichess-chess-openings",
				"name": "lichess-org/chess-openings",
				"url": "https://github.com/lichess-org/chess-openings",
				"license": "CC0-1.0",
				"license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
				"checked_at": "2026-12-22",
				"used_for": ["moves"],
				"locator_format": "lichess-openings-name",
				"url_prefixes": ["https://github.com/lichess-org/chess-openings"],
			},
			{
				"id": "wikibooks-chess-opening-theory",
				"name": "Wikibooks: Chess Opening Theory",
				"url": "https://en.wikibooks.org/wiki/Chess_Opening_Theory",
				"license": "CC BY-SA 4.0",
				"license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
				"checked_at": "2026-12-22",
				"used_for": ["moves", "explanations"],
				"locator_format": "wikibooks-page-title",
				"url_prefixes": ["https://en.wikibooks.org/"],
			},
			{
				"id": "stockfish",
				"name": "Stockfish (engine choice)",
				"url": "https://stockfishchess.org/",
				"license": "Engine output",
				"license_url": "https://stockfishchess.org/",
				"checked_at": "2026-12-23",
				"used_for": ["moves"],
				"locator_format": "engine-best-move",
				"url_prefixes": ["https://stockfishchess.org/"],
			},
			{
				"id": "lichess-opening-explorer",
				"name": "Lichess Opening Explorer",
				"url": "https://lichess.org/analysis#explorer",
				"license": "CC0-1.0",
				"license_url": "https://database.lichess.org/",
				"checked_at": "2026-12-25",
				"used_for": ["popularity", "trap-moves"],
				"locator_format": "explorer-line",
				"url_prefixes": ["https://explorer.lichess.org/"],
			},
		],
	}


def add_engine_move(tree: ContentTree) -> None:
	"""Extend the main line with 4...Nf6 (Wikibooks) and an engine-chosen 5.d3."""
	line = tree.line("giuoco-piano")
	line["moves"] += ["Nf6", "d3"]
	line["move_sources"][1] = {
		"id": "wikibooks-chess-opening-theory",
		"locator": f"{ITALIAN_TITLE}/3...Bc5/4. c3/4...Nf6",
		"up_to_ply": 8,
	}
	line["move_sources"].append({"id": "stockfish", "locator": "best move", "up_to_ply": 9})


def default_course() -> dict[str, Any]:
	return {
		"schema_version": 1,
		"id": COURSE_ID,
		"name": "Italian Game (test)",
		"side": "white",
		"eco_codes": ["C50"],
		"summary": {"text": "A test course.", "provenance": AI},
		"main_line_id": "giuoco-piano",
		"line_order": ["giuoco-piano", "two-knights"],
		"no_trap_reason": "A test course.",
	}


def default_lines() -> dict[str, dict[str, Any]]:
	return {
		"giuoco-piano": {
			"schema_version": 1,
			"id": "giuoco-piano",
			"course_id": COURSE_ID,
			"name": "Giuoco Piano",
			"kind": "main",
			"moves": ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "c3"],
			"move_sources": [
				{
					"id": "lichess-chess-openings",
					"locator": "C50 Italian Game: Giuoco Piano",
					"up_to_ply": 6,
				},
				{
					"id": "wikibooks-chess-opening-theory",
					"locator": f"{ITALIAN_TITLE}/3...Bc5/4. c3",
					"up_to_ply": 7,
				},
			],
			"notes": [{"ply": 7, "text": "Prepares d4.", "provenance": SOURCED}],
			"mistakes": [
				{
					"ply": 7,
					"move": "Bxf7+",
					"title": "Too early",
					"reason": "The bishop is lost for one pawn.",
					"refutation": ["Kxf7"],
					"provenance": SOURCED,
				}
			],
			"summary": _summary(),
			"quiz": default_quiz(),
		},
		"two-knights": {
			"schema_version": 1,
			"id": "two-knights",
			"course_id": COURSE_ID,
			"name": "Two Knights Defense",
			"kind": "side",
			"parent_line_id": "giuoco-piano",
			"moves": ["e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6", "d3"],
			"move_sources": [
				{
					"id": "lichess-chess-openings",
					"locator": "C55 Italian Game: Two Knights Defense",
					"up_to_ply": 6,
				},
				{
					"id": "wikibooks-chess-opening-theory",
					"locator": f"{ITALIAN_TITLE}/3...Nf6/4. d3",
					"up_to_ply": 7,
				},
			],
			"summary": _summary(),
			"quiz": default_quiz(),
		},
	}


def scholars_mate() -> dict[str, Any]:
	"""A trap against Black: 1.e4 e5 2.Qh5 Nc6 3.Bc4 and now not 3...Nf6. Invented numbers."""
	moves = ["e4", "e5", "Qh5", "Nc6", "Bc4"]
	return {
		"schema_version": 1,
		"id": "scholars-mate",
		"name": "Scholar's Mate",
		"against": "black",
		"moves": moves,
		"move_sources": [
			{"id": "lichess-opening-explorer", "locator": " ".join(moves), "up_to_ply": 5}
		],
		"idea": {"text": "Queen and bishop aim at f7.", "provenance": AI},
		"mistakes": [
			{
				"move": "Nf6",
				"title": "Mate on f7",
				"reason": "The queen takes on f7.",
				"refutation": ["Qxf7#"],
				"share": 0.4,
				"provenance": AI,
			}
		],
		"answer": {"move": "g6", "text": "It blocks the queen.", "provenance": AI},
		"popularity": {
			"source_id": "lichess-opening-explorer",
			"url": "https://explorer.lichess.org/lichess?play=e2e4",
			"retrieved_at": "2026-12-25",
			"players": "rated below 1200 on Lichess",
			"games": 1000,
		},
	}


class ContentTree:
	"""A content folder described as plain data."""

	def __init__(self, root: Path) -> None:
		self.root = root
		self.registry = default_registry()
		self.tsv_rows = list(TSV_ROWS)
		self.course = default_course()
		self.lines = default_lines()
		self.course_dir_name = COURSE_ID
		self.line_file_names: dict[str, str] = {}
		# More courses as (course.yaml data, {line id: line data}).
		self.other_courses: list[tuple[dict[str, Any], dict[str, dict[str, Any]]]] = []
		self.traps: list[dict[str, Any]] = []

	def line(self, line_id: str) -> dict[str, Any]:
		"""The data of one line, for changing it before write()."""
		return self.lines[line_id]

	def add_line(self, data: dict[str, Any]) -> None:
		"""Add a line and list it in line_order."""
		self.lines[data["id"]] = copy.deepcopy(data)
		self.course["line_order"].append(data["id"])

	def write(self) -> Path:
		"""Write everything to disk and return the content folder."""
		sources = self.root / "sources"
		names = sources / "lichess-chess-openings"
		names.mkdir(parents=True, exist_ok=True)
		(sources / "sources.yaml").write_text(yaml.safe_dump(self.registry), encoding="utf-8")
		rows = ["eco\tname\tpgn", *("\t".join(row) for row in self.tsv_rows)]
		(names / "c.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8")
		self._write_course(self.course_dir_name, self.course, self.lines, self.line_file_names)
		for course, lines in self.other_courses:
			self._write_course(course["id"], course, lines, {})
		for trap in self.traps:
			path = self.root / "traps" / f"{trap['id']}.yaml"
			path.parent.mkdir(exist_ok=True)
			path.write_text(yaml.safe_dump(trap, sort_keys=False), encoding="utf-8")
		return self.root

	def _write_course(
		self,
		directory_name: str,
		course: dict[str, Any],
		lines: dict[str, dict[str, Any]],
		file_names: dict[str, str],
	) -> None:
		course_dir = self.root / "openings" / directory_name
		(course_dir / "lines").mkdir(parents=True, exist_ok=True)
		(course_dir / "course.yaml").write_text(yaml.safe_dump(course), encoding="utf-8")
		for line_id, data in lines.items():
			name = file_names.get(line_id, line_id)
			path = course_dir / "lines" / f"{name}.yaml"
			path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
