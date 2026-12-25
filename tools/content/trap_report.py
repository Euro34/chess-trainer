"""The engine half of the trap search, spread over several engine processes, and its report."""

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import chess

from app.chess_core.engine import (
	MATE_SCORE_CP,
	EngineSession,
	PositionEvaluation,
	SearchSettings,
	open_engine_session,
)
from app.chess_core.positions import position_key
from app.modules.openings.content.catalog import Catalog

from .http import JsonCache
from .trap_finder import COLOR_NAMES, TrapCandidate, TrapPosition, check_position

MATE_LOSS_CP = MATE_SCORE_CP // 2


class CachedEvaluator:
	"""An engine session that remembers complete evaluations on disk."""

	def __init__(self, session: EngineSession, cache: JsonCache) -> None:
		self._session = session
		self._cache = cache

	def evaluate(self, board: chess.Board) -> PositionEvaluation:
		"""White's view of the position."""
		key = f"evaluate|{self._session.name}|{self._session.settings.nodes}|{position_key(board)}"
		cached = self._cache.get(key)
		if cached is not None:
			best = cached["best_move"]
			return PositionEvaluation(
				**{**cached, "best_move": chess.Move.from_uci(best) if best else None}
			)
		result = self._session.evaluate(board)
		if result.complete:
			best_move = result.best_move.uci() if result.best_move else None
			self._cache.put(key, {**vars(result), "best_move": best_move})
		return result


def check_positions(
	positions: list[TrapPosition],
	catalog: Catalog,
	engine_path: str,
	search: SearchSettings,
	cache: JsonCache,
	engines: int,
) -> list[TrapCandidate]:
	"""Check every position with `engines` processes side by side; strongest traps first."""

	def check_share(share: list[TrapPosition]) -> list[TrapCandidate]:
		with open_engine_session(engine_path, search) as session:
			evaluator = CachedEvaluator(session, cache)
			found = [check_position(position, evaluator, catalog) for position in share]
		return [candidate for candidate in found if candidate is not None]

	shares = [positions[start::engines] for start in range(engines)]
	with ThreadPoolExecutor(engines) as pool:
		candidates = [found for part in pool.map(check_share, shares) for found in part]
	return sorted(candidates, key=lambda candidate: -candidate.strength)


def _numbered(sans: tuple[str, ...]) -> str:
	return " ".join(
		f"{index // 2 + 1}.{san}" if index % 2 == 0 else san for index, san in enumerate(sans)
	)


def _loss_text(loss_cp: int) -> str:
	"""Losses beyond this come from a forced mate."""
	return "mate" if loss_cp >= MATE_LOSS_CP else f"-{loss_cp}"


def describe(candidate: TrapCandidate) -> str:
	"""All measurements of one position, for an author at the command line."""
	replies = "\n".join(
		f"    {reply.san:8} {reply.share:6.1%}  {_loss_text(reply.loss_cp)}"
		for reply in candidate.replies
	)
	verdict = "a trap" if candidate.is_trap else "NOT a trap by our limits"
	return (
		f"{_numbered(candidate.sans)}  [{candidate.name or 'no name'}]\n"
		f"  {verdict}: {candidate.fall_share:.1%} fall in {candidate.position.games:,} games, "
		f"costs {candidate.cost_cp} cp, best reply {candidate.best_reply}\n{replies}"
	)


def _as_data(candidate: TrapCandidate) -> dict[str, object]:
	position = candidate.position
	return {
		"moves": " ".join(candidate.sans),
		"name": candidate.name,
		"set_by": COLOR_NAMES[position.setter],
		"games": position.games,
		"reach": round(position.reach, 3),
		"in_courses": position.in_courses,
		"score_gain": round(position.score_gain, 3),
		"cost_cp": candidate.cost_cp,
		"fall_share": round(candidate.fall_share, 3),
		"strength": round(candidate.strength),
		"best_reply": candidate.best_reply,
		"replies": [
			{
				"move": reply.san,
				"share": round(reply.share, 3),
				"loss_cp": reply.loss_cp,
				"setter_score": round(reply.setter_score, 3),
			}
			for reply in candidate.replies
		],
	}


def write_candidates(
	candidates: list[TrapCandidate], nodes: int, directory: Path, name: str = "candidates"
) -> Path:
	"""Write <name>.json (complete) and <name>.md (for reading)."""
	directory.mkdir(parents=True, exist_ok=True)
	generated = datetime.now(UTC).replace(microsecond=0).isoformat()
	data = {
		"generated_at": generated,
		"players": "rated below 1200",
		"nodes": nodes,
		"candidates": [_as_data(candidate) for candidate in candidates],
	}
	(directory / f"{name}.json").write_text(
		json.dumps(data, indent="\t", ensure_ascii=False) + "\n", encoding="utf-8"
	)
	lines = [
		"# Trap candidates",
		"",
		"From Lichess games (blitz, rapid, classical) of players rated below 1200, checked with",
		f"Stockfish at {nodes:,} nodes. Generated: {generated}.",
		"",
		"- **Reach**: how often these players follow the path if the trap side plays its part.",
		"- **Fall**: the share who then play a move that loses at least 150 cp.",
		"- **Cost**: what the trap move itself loses for the side setting it.",
		"",
		"| Moves | Name | By | Games | Reach | Course | Fall | Cost | Best reply | Falls |",
		"|---|---|---|---|---|---|---|---|---|---|",
	]
	for candidate in candidates:
		position = candidate.position
		falls = ", ".join(
			f"{r.san} {r.share:.0%} ({_loss_text(r.loss_cp)})" for r in candidate.falls
		)
		lines.append(
			f"| {_numbered(candidate.sans)} | {candidate.name or ''} | "
			f"{COLOR_NAMES[position.setter]} | {position.games:,} | {position.reach:.0%} | "
			f"{'yes' if position.in_courses else ''} | {candidate.fall_share:.0%} | "
			f"{_loss_text(candidate.cost_cp)} | {candidate.best_reply} | {falls} |"
		)
	path = directory / f"{name}.md"
	path.write_text("\n".join(lines) + "\n", encoding="utf-8")
	return path
