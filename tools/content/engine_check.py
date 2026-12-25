"""Check every line with the engine and write a report people review.

For each line: every move of the trained side, every listed mistake, and every move of the
punishing side inside a refutation. A move whose source is the engine itself ("engine_move")
must still be the engine's best move, so content never claims an engine choice it did not
make. The engine supports tactical claims only; it does not prove strategic explanations.

For each trap: the move that sets it, the replies that fall into it, the punishing side's moves
in their refutations, and the recommended answer.
"""

import json
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, Protocol

import chess

from app.chess_core.engine import MoveAssessment, SearchSettings
from app.chess_core.positions import board_after, position_key, side_to_move_at_ply
from app.modules.openings.content.traps import Trap
from app.modules.openings.content.validator import Course, Line

from .http import JsonCache
from .trap_finder import MAX_TRAP_COST_CP, MIN_FALL_LOSS_CP

DEFAULT_THRESHOLD_CP = 80
SIDE_COLORS = {"white": chess.WHITE, "black": chess.BLACK}

CheckKind = Literal[
	"line_move", "engine_move", "mistake", "refutation", "trap_move", "trap_fall", "trap_answer"
]
# How the report on all traps is named.
TRAPS_REPORT_ID = "traps"


class Assessor(Protocol):
	"""What the check needs from an engine session (a fake in tests)."""

	@property
	def name(self) -> str: ...

	@property
	def settings(self) -> SearchSettings: ...

	def assess_move(self, board: chess.Board, move: chess.Move) -> MoveAssessment: ...


@dataclass(frozen=True)
class MoveCheck:
	"""One evaluated move and whether a person needs to review it."""

	kind: CheckKind
	line_id: str
	ply: int
	san: str
	best_san: str
	best_cp: int
	move_cp: int
	loss_cp: int
	best_mate: int | None
	move_mate: int | None
	depth: int
	complete: bool
	flag: str | None


@dataclass(frozen=True)
class _Target:
	kind: CheckKind
	line_id: str
	ply: int
	board: chess.Board
	move: chess.Move


def _engine_ply(line: Line, engine_source_ids: frozenset[str]) -> int | None:
	"""The ply an engine source covers (the validator allows only the final move), if any."""
	last = line.file.move_sources[-1]
	return last.up_to_ply if last.id in engine_source_ids else None


def _targets(course: Course, engine_source_ids: frozenset[str]) -> Iterator[_Target]:
	color = SIDE_COLORS[course.file.side]
	for line_id, line in course.lines.items():
		moves = line.file.moves
		engine_ply = _engine_ply(line, engine_source_ids)
		for index, played in enumerate(line.played):
			if side_to_move_at_ply(played.ply) == color:
				kind: CheckKind = "engine_move" if played.ply == engine_ply else "line_move"
				yield _Target(kind, line_id, played.ply, board_after(moves[:index]), played.move)
		for mistake in line.file.mistakes:
			board = board_after(moves[: mistake.ply - 1])
			mistake_move = board.parse_san(mistake.move)
			yield _Target("mistake", line_id, mistake.ply, board.copy(), mistake_move)
			board.push(mistake_move)
			for offset, san in enumerate(mistake.refutation):
				ply = mistake.ply + 1 + offset
				move = board.parse_san(san)
				if side_to_move_at_ply(ply) != color:
					yield _Target("refutation", line_id, ply, board.copy(), move)
				board.push(move)


def _trap_targets(trap: Trap) -> Iterator[_Target]:
	file = trap.file
	before = board_after(file.moves[:-1])
	ply = len(file.moves)
	yield _Target("trap_move", file.id, ply, before, trap.played[-1].move)
	board = board_after(file.moves)
	yield _Target("trap_answer", file.id, ply + 1, board, board.parse_san(file.answer.move))
	for mistake in file.mistakes:
		position = board.copy()
		fall = position.parse_san(mistake.move)
		yield _Target("trap_fall", file.id, ply + 1, position.copy(), fall)
		position.push(fall)
		for offset, san in enumerate(mistake.refutation):
			move = position.parse_san(san)
			if offset % 2 == 0:
				yield _Target("refutation", file.id, ply + 2 + offset, position.copy(), move)
			position.push(move)


def _flag(target: _Target, result: MoveAssessment, threshold: int) -> str | None:
	kind = target.kind
	if not result.complete:
		return "search was cut off by the time limit; result not trusted or cached"
	if kind == "engine_move" and result.best_move != target.move:
		best = target.board.san(result.best_move)
		return f"marked as the engine's choice, but the engine's best move is {best}"
	if kind == "line_move" and result.loss_cp > threshold:
		return f"course move loses {result.loss_cp} cp against the engine's best move"
	if kind == "mistake" and result.loss_cp < threshold:
		return f"listed as a mistake but loses only {result.loss_cp} cp"
	if kind == "refutation" and result.loss_cp > threshold:
		return f"refutation move loses {result.loss_cp} cp against the engine's best move"
	if kind == "trap_move" and result.loss_cp > MAX_TRAP_COST_CP:
		return f"setting the trap costs {result.loss_cp} cp"
	if kind == "trap_fall" and result.loss_cp < MIN_FALL_LOSS_CP:
		return f"listed as falling into the trap but loses only {result.loss_cp} cp"
	if kind == "trap_answer" and result.loss_cp > threshold:
		return f"the recommended answer loses {result.loss_cp} cp"
	return None


def _cache_key(assessor: Assessor, board: chess.Board, move: chess.Move) -> str:
	settings = assessor.settings
	return "|".join(
		[
			"engine-check",
			assessor.name,
			f"nodes={settings.nodes}",
			f"threads={settings.threads}",
			f"hash={settings.hash_mb}",
			position_key(board),
			move.uci(),
		]
	)


def _assess(
	assessor: Assessor, cache: JsonCache, board: chess.Board, move: chess.Move
) -> MoveAssessment:
	key = _cache_key(assessor, board, move)
	cached = cache.get(key)
	if cached is not None:
		return _from_cache(cached)
	result = assessor.assess_move(board, move)
	if result.complete:
		cache.put(key, _to_cache(result))
	return result


def _to_cache(result: MoveAssessment) -> dict[str, object]:
	reply = result.reply.uci() if result.reply else None
	return {**asdict(result), "best_move": result.best_move.uci(), "reply": reply}


def _from_cache(cached: dict[str, Any]) -> MoveAssessment:
	reply = cached.get("reply")
	return MoveAssessment(
		**{
			**cached,
			"best_move": chess.Move.from_uci(cached["best_move"]),
			"reply": chess.Move.from_uci(reply) if reply else None,
		}
	)


def check_course(
	course: Course,
	assessor: Assessor,
	cache: JsonCache,
	threshold: int = DEFAULT_THRESHOLD_CP,
	engine_source_ids: frozenset[str] = frozenset(),
) -> list[MoveCheck]:
	"""Evaluate every target move of a course. `engine_source_ids` name engine move sources."""
	return _check(_targets(course, engine_source_ids), assessor, cache, threshold)


def check_traps(
	traps: Iterable[Trap],
	assessor: Assessor,
	cache: JsonCache,
	threshold: int = DEFAULT_THRESHOLD_CP,
) -> list[MoveCheck]:
	"""Evaluate every target move of all traps."""
	targets = (target for trap in traps for target in _trap_targets(trap))
	return _check(targets, assessor, cache, threshold)


def _check(
	targets: Iterable[_Target], assessor: Assessor, cache: JsonCache, threshold: int
) -> list[MoveCheck]:
	checks: list[MoveCheck] = []
	for target in targets:
		result = _assess(assessor, cache, target.board, target.move)
		checks.append(
			MoveCheck(
				kind=target.kind,
				line_id=target.line_id,
				ply=target.ply,
				san=target.board.san(target.move),
				best_san=target.board.san(result.best_move),
				best_cp=result.best_score_cp,
				move_cp=result.move_score_cp,
				loss_cp=result.loss_cp,
				best_mate=result.best_mate,
				move_mate=result.move_mate,
				depth=result.depth,
				complete=result.complete,
				flag=_flag(target, result, threshold),
			)
		)
	return checks


def _score_text(cp: int, mate: int | None) -> str:
	return f"mate {mate}" if mate is not None else f"{cp:+d}"


def write_report(
	course_id: str,
	checks: list[MoveCheck],
	assessor: Assessor,
	threshold: int,
	directory: Path,
) -> tuple[Path, Path]:
	"""Write <course>.json (complete data) and <course>.md (for reading) into `directory`."""
	directory.mkdir(parents=True, exist_ok=True)
	settings = assessor.settings
	header = {
		"course_id": course_id,
		"engine": assessor.name,
		"nodes": settings.nodes,
		"threads": settings.threads,
		"hash_mb": settings.hash_mb,
		"threshold_cp": threshold,
		"generated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
	}
	json_path = directory / f"{course_id}.json"
	json_path.write_text(
		json.dumps({**header, "checks": [asdict(check) for check in checks]}, indent="\t") + "\n",
		encoding="utf-8",
	)
	flagged = [check for check in checks if check.flag]
	lines = [
		f"# Engine check: {course_id}",
		"",
		f"Engine: {assessor.name}, {settings.nodes:,} nodes per search, "
		f"{settings.threads} thread, {settings.hash_mb} MB hash, cleared between searches.",
		f"Generated: {header['generated_at']}. Threshold: {threshold} cp.",
		"Scores are centipawns from the mover's point of view.",
		"",
		f"**{len(checks)} moves checked, {len(flagged)} flagged for review.**",
		"",
		"| Line | Ply | Kind | Move | Engine best | Best | Move | Loss | Depth | Flag |",
		"|---|---|---|---|---|---|---|---|---|---|",
	]
	for check in checks:
		lines.append(
			f"| {check.line_id} | {check.ply} | {check.kind} | {check.san} | {check.best_san} | "
			f"{_score_text(check.best_cp, check.best_mate)} | "
			f"{_score_text(check.move_cp, check.move_mate)} | {check.loss_cp} | {check.depth} | "
			f"{check.flag or ''} |"
		)
	markdown_path = directory / f"{course_id}.md"
	markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
	return json_path, markdown_path
