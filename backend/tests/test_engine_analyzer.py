"""The shared live-judging engine (real Stockfish; skipped where it is not installed)."""

import chess
import pytest

from app.chess_core.analysis import EngineAnalyzer
from app.chess_core.engine import SearchSettings
from app.chess_core.positions import board_after
from app.modules.game_analysis.engine_check import engine_evaluator_factory
from tests.test_engine_assessment import BLACKBURNE, ENGINE

FAST = SearchSettings(nodes=100_000, time_limit_seconds=30)
CACHE_SIZE = 8

pytestmark = pytest.mark.skipif(ENGINE is None, reason="Stockfish is not installed here")


def make_analyzer(settings: SearchSettings = FAST, path: str | None = None) -> EngineAnalyzer:
	assert ENGINE is not None
	return EngineAnalyzer(path or ENGINE, settings, CACHE_SIZE)


def test_blunder_comes_with_the_punishing_reply() -> None:
	board = board_after(BLACKBURNE)
	analyzer = make_analyzer()
	try:
		result = analyzer.assess(board, board.parse_san("Nxe5"))
	finally:
		analyzer.close()
	assert result is not None
	assert result.reply is not None
	after = board.copy()
	after.push(board.parse_san("Nxe5"))
	assert after.san(result.reply) == "Qg5"
	assert analyzer.name is not None
	assert analyzer.name.startswith("Stockfish")


def test_results_are_cached() -> None:
	board = board_after(BLACKBURNE)
	move = board.parse_san("Nxd4")
	analyzer = make_analyzer()
	try:
		first = analyzer.assess(board, move)
		second = analyzer.assess(board, move)
	finally:
		analyzer.close()
	assert first is not None
	assert second is first


def test_cut_off_search_returns_nothing() -> None:
	analyzer = make_analyzer(SearchSettings(nodes=500_000_000, time_limit_seconds=0.05))
	board = chess.Board()
	try:
		assert analyzer.assess(board, board.parse_san("e4")) is None
	finally:
		analyzer.close()


def test_missing_engine_returns_nothing() -> None:
	analyzer = make_analyzer(path="/nonexistent/stockfish")
	board = chess.Board()
	assert analyzer.assess(board, board.parse_san("e4")) is None


def test_engine_restarts_after_close() -> None:
	analyzer = make_analyzer()
	board = chess.Board()
	try:
		assert analyzer.assess(board, board.parse_san("e4")) is not None
		analyzer.close()
		assert analyzer.assess(board, board.parse_san("d4")) is not None
	finally:
		analyzer.close()


def test_reply_is_found_when_the_engine_line_is_short() -> None:
	# At this node count Stockfish reports a line holding only 2.Qh5 itself.
	board = board_after(["e4", "e5"])
	analyzer = make_analyzer(SearchSettings(nodes=300_000, time_limit_seconds=30))
	try:
		result = analyzer.assess(board, board.parse_san("Qh5"))
	finally:
		analyzer.close()
	assert result is not None
	assert result.reply is not None


def test_positions_are_evaluated_from_whites_point_of_view() -> None:
	# Black has just blundered the queen: White is far ahead whoever is to move.
	board = board_after(["e4", "e5", "Qh5", "Qg5", "Qxg5"])
	analyzer = make_analyzer()
	try:
		first = analyzer.evaluate(board)
		second = analyzer.evaluate(board)
	finally:
		analyzer.close()
	assert first is not None
	assert first.score_cp > 500
	assert first.best_move is not None
	assert second is first


def test_top_lines_are_distinct_best_first_and_cached() -> None:
	board = board_after(["e4", "e5", "Qh5", "Qg5", "Qxg5"])
	analyzer = make_analyzer()
	try:
		first = analyzer.top_lines(board, 3)
		second = analyzer.top_lines(board, 3)
	finally:
		analyzer.close()
	assert first is not None
	assert len(first.lines) == 3
	assert len({line.moves[0] for line in first.lines}) == 3
	scores = [line.score_cp for line in first.lines]
	assert scores == sorted(scores)  # Black to move: Black's best line is White's lowest score
	assert scores[0] > 500
	assert second is first


def test_my_games_engine_check_uses_its_own_engine_process() -> None:
	assert ENGINE is not None
	factory = engine_evaluator_factory(ENGINE, FAST)
	with factory() as evaluator:
		# White to move after 1.e4 e5 2.Qh5 Nc6 3.Bc4 Nf6??: Qxf7 is mate.
		board = board_after(["e4", "e5", "Qh5", "Nc6", "Bc4", "Nf6"])
		result = evaluator.evaluate(board)
	assert result is not None
	assert result.mate == 1
	assert result.best_move == board.parse_san("Qxf7#")
