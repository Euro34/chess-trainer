"""Positions and move sequences. Pure chess logic, shared by every training module."""

from collections.abc import Sequence
from dataclasses import dataclass

import chess

# A FEN has six fields; positions are identified by the first four (placement, side to move,
# castling, en passant). The move counters are left out so transpositions compare equal.
POSITION_KEY_FIELDS = 4


def position_key(board: chess.Board) -> str:
	"""Identify a position for transpositions: en passant is included only when it is legal."""
	return " ".join(board.fen(en_passant="legal").split(" ")[:POSITION_KEY_FIELDS])


def side_to_move_at_ply(ply: int) -> chess.Color:
	"""The side that makes the move numbered `ply` (1-based half-moves from the start)."""
	return chess.WHITE if ply % 2 == 1 else chess.BLACK


class MoveSequenceError(ValueError):
	"""A move in a sequence cannot be played."""

	def __init__(self, ply: int, san: str, reason: str) -> None:
		super().__init__(f"ply {ply} ({san}): {reason}")
		self.ply = ply
		self.san = san
		self.reason = reason


@dataclass(frozen=True)
class PlayedMove:
	"""One move of a replayed sequence, with the positions before and after it."""

	ply: int
	written_san: str
	canonical_san: str
	move: chess.Move
	key_before: str
	key_after: str


def parse_move(board: chess.Board, san: str, ply: int) -> chess.Move:
	"""Parse SAN in this position, raising MoveSequenceError with a readable reason."""
	try:
		return board.parse_san(san)
	except chess.AmbiguousMoveError:
		raise MoveSequenceError(ply, san, "ambiguous move") from None
	except chess.IllegalMoveError:
		raise MoveSequenceError(ply, san, "illegal move") from None
	except chess.InvalidMoveError:
		raise MoveSequenceError(ply, san, "not a valid SAN move") from None


def replay(
	moves: Sequence[str], board: chess.Board | None = None, first_ply: int = 1
) -> list[PlayedMove]:
	"""Play SAN moves from `board` (default: the starting position) without changing it."""
	current = board.copy() if board is not None else chess.Board()
	played: list[PlayedMove] = []
	for offset, san in enumerate(moves):
		ply = first_ply + offset
		move = parse_move(current, san, ply)
		key_before = position_key(current)
		canonical = current.san(move)
		current.push(move)
		played.append(PlayedMove(ply, san, canonical, move, key_before, position_key(current)))
	return played


def board_after(moves: Sequence[str]) -> chess.Board:
	"""The board after playing SAN moves from the starting position."""
	board = chess.Board()
	for ply, san in enumerate(moves, start=1):
		board.push(parse_move(board, san, ply))
	return board
