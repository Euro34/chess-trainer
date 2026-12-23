"""The engine's view of any position: POST /api/analysis/evaluate (for the evaluation bar) and
POST /api/analysis/top-lines (the best continuations, shown when a line is finished).

It lives beside the health check rather than in a training module because every module
(openings now, tactics later) shows the same evaluation.
"""

from typing import Annotated, Literal

import chess
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from app.chess_core.engine import EngineLine
from app.core.errors import AppError, ErrorResponse
from app.runtime import Runtime, get_runtime

# A FEN is at most about 90 characters; anything far longer is not a position.
MAX_FEN_LENGTH = 120
# How many continuations to show, and how many half-moves of each.
TOP_LINE_COUNT = 3
TOP_LINE_MAX_PLIES = 10
HTTP_UNPROCESSABLE = 422

router = APIRouter(prefix="/analysis", tags=["analysis"])

Outcome = Literal["checkmate", "stalemate", "draw"]


class EvaluateRequest(BaseModel):
	"""A position in FEN."""

	fen: Annotated[str, Field(max_length=MAX_FEN_LENGTH)]


class EngineMove(BaseModel):
	"""A move in UCI and SAN."""

	uci: str
	san: str


class EvaluationResponse(BaseModel):
	"""The evaluation from White's point of view. `available` is False without an engine."""

	available: bool
	engine_name: str | None
	depth: int | None
	score_cp: int | None
	# Moves to mate: positive when White mates, negative when Black mates.
	mate: int | None
	best_move: EngineMove | None
	# Set when the game is already over; then no engine is needed.
	outcome: Outcome | None


class TopLine(BaseModel):
	"""One continuation, scored from White's point of view."""

	score_cp: int
	# Moves to mate: positive when White mates, negative when Black mates.
	mate: int | None
	moves: list[EngineMove]


class TopLinesResponse(BaseModel):
	"""The engine's best continuations, best first. Empty when unavailable or the game is over."""

	available: bool
	engine_name: str | None
	depth: int | None
	lines: list[TopLine]
	outcome: Outcome | None


def _parse_fen(fen: str) -> chess.Board:
	try:
		board = chess.Board(fen)
	except ValueError:
		board = None
	if board is None or not board.is_valid():
		raise AppError(HTTP_UNPROCESSABLE, "invalid_fen", "That is not a valid position.")
	return board


def _finished(board: chess.Board) -> EvaluationResponse | None:
	outcome = board.outcome()
	if outcome is None:
		return None
	if outcome.termination == chess.Termination.CHECKMATE:
		kind: Outcome = "checkmate"
	elif outcome.termination == chess.Termination.STALEMATE:
		kind = "stalemate"
	else:
		kind = "draw"
	return EvaluationResponse(
		available=True,
		engine_name=None,
		depth=None,
		score_cp=None,
		mate=None,
		best_move=None,
		outcome=kind,
	)


UNAVAILABLE = EvaluationResponse(
	available=False,
	engine_name=None,
	depth=None,
	score_cp=None,
	mate=None,
	best_move=None,
	outcome=None,
)


# Plain `def`: the search can take a second, so FastAPI runs it in a thread.
@router.post(
	"/evaluate",
	responses={422: {"model": ErrorResponse, "description": "Not a valid position."}},
)
def evaluate(
	request: EvaluateRequest, runtime: Annotated[Runtime, Depends(get_runtime)]
) -> EvaluationResponse:
	"""Evaluate a position with the engine (cached by position)."""
	board = _parse_fen(request.fen)
	finished = _finished(board)
	if finished is not None:
		return finished
	analyzer = runtime.analyzer
	result = analyzer.evaluate(board) if analyzer else None
	if result is None:
		return UNAVAILABLE
	best = result.best_move
	return EvaluationResponse(
		available=True,
		engine_name=(analyzer.name if analyzer else None)
		or (runtime.engine_info.name if runtime.engine_info else None),
		depth=result.depth,
		score_cp=result.score_cp,
		mate=result.mate,
		best_move=EngineMove(uci=best.uci(), san=board.san(best)) if best else None,
		outcome=None,
	)


def _top_line(board: chess.Board, line: EngineLine) -> TopLine:
	"""Write a principal variation in SAN, cut to TOP_LINE_MAX_PLIES half-moves."""
	replay = board.copy()
	moves = []
	for move in line.moves[:TOP_LINE_MAX_PLIES]:
		moves.append(EngineMove(uci=move.uci(), san=replay.san(move)))
		replay.push(move)
	return TopLine(score_cp=line.score_cp, mate=line.mate, moves=moves)


@router.post(
	"/top-lines",
	responses={422: {"model": ErrorResponse, "description": "Not a valid position."}},
)
def top_lines(
	request: EvaluateRequest, runtime: Annotated[Runtime, Depends(get_runtime)]
) -> TopLinesResponse:
	"""The engine's three best continuations in a position (cached by position)."""
	board = _parse_fen(request.fen)
	finished = _finished(board)
	if finished is not None:
		return TopLinesResponse(
			available=True, engine_name=None, depth=None, lines=[], outcome=finished.outcome
		)
	analyzer = runtime.analyzer
	result = analyzer.top_lines(board, TOP_LINE_COUNT) if analyzer else None
	if result is None:
		return TopLinesResponse(
			available=False, engine_name=None, depth=None, lines=[], outcome=None
		)
	return TopLinesResponse(
		available=True,
		engine_name=(analyzer.name if analyzer else None)
		or (runtime.engine_info.name if runtime.engine_info else None),
		depth=result.depth,
		lines=[_top_line(board, line) for line in result.lines],
		outcome=None,
	)
