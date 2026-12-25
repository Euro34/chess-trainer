"""Content tools. Run inside the tools container: `make validate-content`, `make engine-check`.

Commands:
  validate                 check all content; exit 1 on errors
  engine-check [COURSE]    evaluate lines with Stockfish and write content/reports/engine/
  import-lichess-openings  download the CC0 opening-name TSVs at a pinned commit
  wikibooks MOVE...        show the Wikibooks page for a move sequence (for authoring)
  explorer MOVE...         show move popularity (needs LICHESS_TOKEN in .env)
  names MOVE...            show the Lichess opening names along a move sequence
  find-traps [COURSE]...   look for traps in games below 1200, in all openings or after each
                           course's first moves (needs LICHESS_TOKEN)
  check-trap "MOVES"...    measure chosen lines like find-traps does (needs LICHESS_TOKEN)
  engine-best MOVE...      show the engine's best move after a sequence (content-check limits)
"""

import argparse
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

import chess.engine

from app.chess_core.engine import SearchSettings, open_engine_session
from app.chess_core.positions import MoveSequenceError, replay
from app.core.config import Settings
from app.modules.openings.content.catalog import load_catalog
from app.modules.openings.content.loader import OPENING_NAMES_DIR, SOURCES_DIR
from app.modules.openings.content.opening_names import load_opening_names
from app.modules.openings.content.schema import SourceEntry
from app.modules.openings.content.stats import count_origins, provenances, trap_provenances

from .engine_check import (
	DEFAULT_THRESHOLD_CP,
	TRAPS_REPORT_ID,
	MoveCheck,
	check_course,
	check_traps,
	write_report,
)
from .explorer import ExplorerClient, ExplorerUnavailableError, read_token
from .http import HttpClient, HttpError, JsonCache
from .lichess_import import DatasetImportError, import_opening_names
from .trap_finder import Crawler, TrapPosition, line_position, measure_position
from .trap_report import CachedEvaluator, check_positions, describe, write_candidates
from .wikibooks import WikibooksClient, title_for_moves

CACHE_DIR = Path(__file__).resolve().parent / ".cache"
REPORTS_DIR = "reports/engine"
TRAP_REPORTS_DIR = "reports/traps"
ALL_CANDIDATES = "candidates"
DEFAULT_TRAP_REQUESTS = 3000
DEFAULT_COURSE_TRAP_REQUESTS = 60
DEFAULT_TRAP_ENGINES = 3
WIKITEXT_PREVIEW_CHARS = 6000
ENGINE_FAILED_EXIT = 2


def _content_dir(settings: Settings) -> Path:
	return settings.content_dir


def cmd_validate(settings: Settings) -> int:
	"""Print every issue and a per-course summary."""
	result = load_catalog(_content_dir(settings))
	for issue in result.issues:
		print(issue)
	for course_id, course in result.catalog.courses.items():
		origins = count_origins(provenances(course))
		print(
			f"{course_id}: {len(course.lines)} lines, "
			f"{origins['sourced']} sourced texts, {origins['ai']} AI-written texts"
		)
	traps = result.catalog.traps.traps.values()
	if traps:
		origins = count_origins(text for trap in traps for text in trap_provenances(trap))
		white = sum(trap.file.against == "white" for trap in traps)
		print(
			f"traps: {len(traps)} ({white} against White, {len(traps) - white} against Black), "
			f"{origins['sourced']} sourced texts, {origins['ai']} AI-written texts"
		)
	print(f"{len(result.errors)} errors, {len(result.warnings)} warnings")
	return 1 if result.errors else 0


def _engine_source_ids(sources: Iterable[SourceEntry]) -> frozenset[str]:
	return frozenset(entry.id for entry in sources if entry.locator_format == "engine-best-move")


def _search_settings(settings: Settings, nodes: int | None) -> SearchSettings:
	"""The content-check limits, so an engine move found by `engine-best` repeats in the check."""
	return SearchSettings(
		nodes=nodes or settings.engine_nodes,
		time_limit_seconds=settings.engine_time_limit_seconds,
		threads=settings.engine_threads,
		hash_mb=settings.engine_hash_mb,
	)


def cmd_engine_best(settings: Settings, moves: Sequence[str]) -> int:
	"""Print the engine's best move after a sequence, for a line's final engine move."""
	try:
		played = replay(moves)
	except MoveSequenceError as error:
		print(error, file=sys.stderr)
		return 1
	board = chess.Board()
	for move in played:
		board.push(move.move)
	if board.is_game_over():
		print("The game is over in that position.", file=sys.stderr)
		return 1
	search = _search_settings(settings, None)
	with open_engine_session(settings.engine_path, search) as session:
		evaluation = session.evaluate(board)
		engine_name = session.name
	if not evaluation.complete or evaluation.best_move is None:
		print("The search did not complete; no move to report.", file=sys.stderr)
		return 1
	mate = evaluation.mate
	score = f"mate {mate}" if mate is not None else f"{evaluation.score_cp:+d}"
	print(
		f"best move: {board.san(evaluation.best_move)}  (score {score} cp from White's view, "
		f"depth {evaluation.depth}, {engine_name}, {search.nodes:,} nodes)"
	)
	return 0


def cmd_engine_check(
	settings: Settings, course_ids: Sequence[str], nodes: int | None, threshold: int
) -> int:
	"""Evaluate courses and traps and write reports; exit 1 if anything is flagged.

	`traps` can be named like a course; without names everything is checked.
	"""
	result = load_catalog(_content_dir(settings))
	if result.errors:
		print("Content has errors; run validate first.", file=sys.stderr)
		return 1
	traps = result.catalog.traps.traps
	known = [*result.catalog.courses, *([TRAPS_REPORT_ID] if traps else [])]
	selected = course_ids or known
	unknown = [course_id for course_id in selected if course_id not in known]
	if unknown:
		print(f"Unknown course: {', '.join(unknown)}", file=sys.stderr)
		return 1
	search = _search_settings(settings, nodes)
	cache = JsonCache(CACHE_DIR / "engine")
	engine_ids = _engine_source_ids(result.catalog.sources.values())
	flagged_total = 0
	try:
		with open_engine_session(settings.engine_path, search) as session:
			for course_id in selected:
				checks: list[MoveCheck]
				if course_id == TRAPS_REPORT_ID:
					checks = check_traps(traps.values(), session, cache, threshold)
				else:
					course = result.catalog.courses[course_id]
					checks = check_course(course, session, cache, threshold, engine_ids)
				_, report_path = write_report(
					course_id, checks, session, threshold, _content_dir(settings) / REPORTS_DIR
				)
				flagged = [check for check in checks if check.flag]
				flagged_total += len(flagged)
				summary = f"{len(checks)} moves checked, {len(flagged)} flagged"
				print(f"{course_id}: {summary} -> {report_path.name}")
				for check in flagged:
					print(f"  {check.line_id} ply {check.ply} {check.san}: {check.flag}")
	except chess.engine.EngineTerminatedError as error:
		# Completed results are already cached, so a rerun continues where this one stopped.
		print(
			f"The engine stopped unexpectedly ({error}). Exit code -9 usually means the "
			"container ran out of memory. No report was written for the unfinished course.",
			file=sys.stderr,
		)
		return ENGINE_FAILED_EXIT
	return 1 if flagged_total else 0


def cmd_import(settings: Settings, commit: str) -> int:
	"""Download the opening-name dataset."""
	http = HttpClient()
	destination = _content_dir(settings) / SOURCES_DIR / OPENING_NAMES_DIR
	try:
		written = import_opening_names(commit, destination, http.get)
	except (HttpError, DatasetImportError) as error:
		print(f"Import failed: {error}", file=sys.stderr)
		return 1
	for path in written:
		print(f"wrote {path}")
	return 0


def cmd_wikibooks(moves: Sequence[str], refresh: bool, full: bool) -> int:
	"""Show the page for a move sequence, its permalink and the next moves it has pages for."""
	client = WikibooksClient(HttpClient(), JsonCache(CACHE_DIR / "wikibooks"))
	title = title_for_moves(moves)
	try:
		page = client.page(title, refresh=refresh)
		children = client.child_moves(title)
	except HttpError as error:
		print(f"Wikibooks request failed: {error}", file=sys.stderr)
		return 1
	print(f"title:      {title}")
	if page is None:
		print("page:       does not exist")
		return 1
	print(f"revision:   {page.revision_id} ({page.revision_time})")
	print(f"permalink:  {page.permalink}")
	print(f"retrieved:  {page.retrieved_at}")
	print("next pages: " + (", ".join(child.rsplit("/", 1)[1] for child in children) or "none"))
	print("-" * 80)
	text = page.wikitext if full else page.wikitext[:WIKITEXT_PREVIEW_CHARS]
	print(text)
	return 0


def cmd_explorer(moves: Sequence[str]) -> int:
	"""Show the most played moves in masters and strong player games."""
	try:
		token = read_token()
	except ExplorerUnavailableError as error:
		print(error, file=sys.stderr)
		return 1
	try:
		uci = [played.move.uci() for played in replay(moves)]
	except MoveSequenceError as error:
		print(error, file=sys.stderr)
		return 1
	client = ExplorerClient(HttpClient(), JsonCache(CACHE_DIR / "explorer"), token)
	for database in ("masters", "lichess"):
		try:
			stats = client.moves(database, uci)
		except HttpError as error:
			print(f"Explorer request failed: {error}", file=sys.stderr)
			return 1
		total = sum(stat.games for stat in stats) or 1
		print(f"{database}:")
		for stat in stats:
			print(f"  {stat.san:8} {stat.games:>9} games  {100 * stat.games / total:5.1f}%")
	return 0


def cmd_find_traps(
	settings: Settings, course_ids: Sequence[str], max_requests: int | None, engines: int
) -> int:
	"""Collect uneven positions from beginners' games, check them, and write the candidates."""
	try:
		token = read_token()
	except ExplorerUnavailableError as error:
		print(error, file=sys.stderr)
		return 1
	catalog = load_catalog(_content_dir(settings)).catalog
	if unknown := [course_id for course_id in course_ids if course_id not in catalog.courses]:
		print(f"unknown course: {', '.join(unknown)}", file=sys.stderr)
		return 1
	client = ExplorerClient(HttpClient(), JsonCache(CACHE_DIR / "explorer"), token)
	search = _search_settings(settings, settings.judge_engine_nodes)
	cache = JsonCache(CACHE_DIR / "engine")
	reports = _content_dir(settings) / TRAP_REPORTS_DIR

	def check(positions: list[TrapPosition], name: str) -> None:
		print(f"{name}: asking the engine about {len(positions)} positions", flush=True)
		found = check_positions(positions, catalog, settings.engine_path, search, cache, engines)
		path = write_candidates(found, search.nodes, reports, name)
		print(f"{len(found)} trap candidates -> {path.name}", flush=True)

	try:
		for course_id in course_ids:
			crawler = Crawler(client, catalog, max_requests or DEFAULT_COURSE_TRAP_REQUESTS)
			check(crawler.run_course(catalog.courses[course_id]), course_id)
		if not course_ids:
			crawler = Crawler(client, catalog, max_requests or DEFAULT_TRAP_REQUESTS)
			check(crawler.run(lambda text: print(text, flush=True)), ALL_CANDIDATES)
	except HttpError as error:
		print(f"Explorer request failed: {error}", file=sys.stderr)
		return 1
	return 0


def cmd_check_trap(settings: Settings, lines: Sequence[str]) -> int:
	"""Print how often players below 1200 fall into each line's last move, and what it costs."""
	catalog = load_catalog(_content_dir(settings)).catalog
	search = _search_settings(settings, settings.judge_engine_nodes)
	try:
		# All lines first, so that a typing mistake shows before the slow part.
		sequences = [[played.move.uci() for played in replay(line.split())] for line in lines]
		client = ExplorerClient(HttpClient(), JsonCache(CACHE_DIR / "explorer"), read_token())
		with open_engine_session(settings.engine_path, search) as session:
			evaluator = CachedEvaluator(session, JsonCache(CACHE_DIR / "engine"))
			for line, moves in zip(lines, sequences, strict=True):
				measured = measure_position(line_position(client, moves), evaluator, catalog)
				print(describe(measured) if measured else f"{line}: no result", flush=True)
	except (ExplorerUnavailableError, HttpError, MoveSequenceError) as error:
		print(error, file=sys.stderr)
		return 1
	return 0


def cmd_names(settings: Settings, moves: Sequence[str]) -> int:
	"""Print the opening names of every position along a move sequence."""
	names, issues = load_opening_names(_content_dir(settings) / SOURCES_DIR / OPENING_NAMES_DIR)
	for issue in issues:
		print(issue, file=sys.stderr)
	try:
		played = replay(moves)
	except MoveSequenceError as error:
		print(error, file=sys.stderr)
		return 1
	for move in played:
		labels = "; ".join(opening.label for opening in names.named_at(move.key_after))
		print(f"{move.ply:>3} {move.canonical_san:8} {labels}")
	return 0


def build_parser() -> argparse.ArgumentParser:
	"""Command-line arguments."""
	parser = argparse.ArgumentParser(
		prog="python -m tools.content",
		description=__doc__,
		formatter_class=argparse.RawDescriptionHelpFormatter,
	)
	commands = parser.add_subparsers(dest="command", required=True)
	commands.add_parser("validate")
	engine = commands.add_parser("engine-check")
	engine.add_argument("courses", nargs="*")
	engine.add_argument("--nodes", type=int)
	engine.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD_CP)
	importer = commands.add_parser("import-lichess-openings")
	importer.add_argument("--commit", required=True)
	wikibooks = commands.add_parser("wikibooks")
	wikibooks.add_argument("moves", nargs="*")
	wikibooks.add_argument("--refresh", action="store_true")
	wikibooks.add_argument("--full", action="store_true")
	explorer = commands.add_parser("explorer")
	explorer.add_argument("moves", nargs="*")
	names = commands.add_parser("names")
	names.add_argument("moves", nargs="+")
	traps = commands.add_parser("find-traps")
	traps.add_argument("courses", nargs="*")
	traps.add_argument("--requests", type=int)
	traps.add_argument("--engines", type=int, default=DEFAULT_TRAP_ENGINES)
	check_trap = commands.add_parser("check-trap")
	check_trap.add_argument("lines", nargs="+")
	best = commands.add_parser("engine-best")
	best.add_argument("moves", nargs="+")
	return parser


def main(argv: Sequence[str] | None = None) -> int:
	"""Run a command and return its exit status."""
	args = build_parser().parse_args(argv)
	settings = Settings()
	match args.command:
		case "validate":
			return cmd_validate(settings)
		case "engine-check":
			return cmd_engine_check(settings, args.courses, args.nodes, args.threshold)
		case "import-lichess-openings":
			return cmd_import(settings, args.commit)
		case "wikibooks":
			return cmd_wikibooks(args.moves, args.refresh, args.full)
		case "explorer":
			return cmd_explorer(args.moves)
		case "find-traps":
			return cmd_find_traps(settings, args.courses, args.requests, args.engines)
		case "check-trap":
			return cmd_check_trap(settings, args.lines)
		case "names":
			return cmd_names(settings, args.moves)
		case "engine-best":
			return cmd_engine_best(settings, args.moves)
	return 2


if __name__ == "__main__":
	sys.exit(main())
