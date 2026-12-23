"""Move assessment with the real engine (skipped where Stockfish is not installed)."""

import shutil

import pytest

from app.chess_core.engine import SearchSettings, open_engine_session
from app.chess_core.positions import board_after
from app.core.config import Settings

ENGINE = shutil.which("stockfish") or shutil.which(Settings.model_fields["engine_path"].default)
# Small enough to keep tests fast, large enough to see a lost knight.
TEST_SETTINGS = SearchSettings(nodes=200_000, time_limit_seconds=30)
BLACKBURNE = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Nd4"]

pytestmark = pytest.mark.skipif(ENGINE is None, reason="Stockfish is not installed here")


def test_blunder_loses_much_more_than_the_sound_move() -> None:
	assert ENGINE is not None
	board = board_after(BLACKBURNE)
	with open_engine_session(ENGINE, TEST_SETTINGS) as session:
		blunder = session.assess_move(board, board.parse_san("Nxe5"))
		sound = session.assess_move(board, board.parse_san("Nxd4"))
	assert blunder.complete
	assert sound.complete
	assert blunder.loss_cp > 150
	assert sound.loss_cp < 80


def test_results_repeat_exactly() -> None:
	assert ENGINE is not None
	board = board_after(BLACKBURNE)
	move = board.parse_san("O-O")
	with open_engine_session(ENGINE, TEST_SETTINGS) as session:
		first = session.assess_move(board, move)
		second = session.assess_move(board, move)
	assert first == second


def test_time_limit_marks_the_result_incomplete() -> None:
	assert ENGINE is not None
	board = board_after(BLACKBURNE)
	cut_off = SearchSettings(nodes=500_000_000, time_limit_seconds=0.2)
	with open_engine_session(ENGINE, cut_off) as session:
		result = session.assess_move(board, board.parse_san("Nxd4"))
	assert result.complete is False
