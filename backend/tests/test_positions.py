"""Position keys and move replay in chess_core."""

import chess
import pytest

from app.chess_core.positions import (
	MoveSequenceError,
	board_after,
	position_key,
	replay,
	side_to_move_at_ply,
)


def test_key_drops_move_counters() -> None:
	key = position_key(chess.Board())
	assert key == "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq -"


def test_key_leaves_out_en_passant_when_no_capture_is_possible() -> None:
	# After 1. e4 the FEN names e3, but no black pawn can capture there.
	assert position_key(board_after(["e4"])).endswith(" -")


def test_key_keeps_en_passant_when_a_capture_is_legal() -> None:
	board = board_after(["e4", "a6", "e5", "d5"])
	assert position_key(board).endswith(" d6")


def test_transposed_move_orders_give_the_same_key() -> None:
	first = board_after(["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "c3", "Nf6", "d3"])
	second = board_after(["e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6", "d3", "Bc5", "c3"])
	assert position_key(first) == position_key(second)


def test_replay_reports_canonical_san_and_keys() -> None:
	played = replay(["e4", "e5", "Bc4", "Nc6", "Qh5", "Nf6", "Qxf7"])
	assert played[-1].canonical_san == "Qxf7#"
	assert played[-1].written_san == "Qxf7"
	assert played[1].key_before == played[0].key_after


@pytest.mark.parametrize(
	("moves", "ply", "reason"),
	[
		(["e4", "e5", "Ke3"], 3, "illegal move"),
		(["e4", "Zz9"], 2, "not a valid SAN move"),
		(["Nf3", "d5", "Nc3", "e5", "Bc4"], 5, "illegal move"),
	],
)
def test_replay_names_the_bad_ply(moves: list[str], ply: int, reason: str) -> None:
	with pytest.raises(MoveSequenceError) as raised:
		replay(moves)
	assert raised.value.ply == ply
	assert raised.value.reason == reason


def test_ambiguous_move_is_reported() -> None:
	# Knights on b1 and f1 can both reach d2.
	board = chess.Board("4k3/8/8/8/8/8/8/1N1K1N2 w - - 0 1")
	with pytest.raises(MoveSequenceError, match="ambiguous"):
		replay(["Nd2"], board=board)


def test_side_to_move_at_ply() -> None:
	assert side_to_move_at_ply(1) == chess.WHITE
	assert side_to_move_at_ply(6) == chess.BLACK
