"""Result statistics: Elo expectation, intervals and evidence labels."""

import math

import pytest

from app.modules.game_analysis.stats import (
	Estimate,
	GameOutcome,
	Interval,
	estimate,
	expected_score,
	label,
	rating_difference,
	rating_gap,
	result_stats,
)

MIN_GAMES = 10


def test_expected_score_is_symmetric_and_half_for_equal_ratings() -> None:
	assert expected_score(1500, 1500) == 0.5
	assert expected_score(1600, 1400) + expected_score(1400, 1600) == pytest.approx(1)
	# 400 points ahead: expected score 10/11 by the Elo formula.
	assert expected_score(1900, 1500) == pytest.approx(10 / 11)


def test_estimate_uses_the_normal_approximation() -> None:
	values = [1.0, 0.0, 1.0, 0.0]
	result = estimate(values)
	margin = 1.96 * math.sqrt(1 / 3) / 2
	assert result.n == 4
	assert result.mean == 0.5
	assert result.interval is not None
	assert (result.interval.low, result.interval.high) == pytest.approx(
		(0.5 - margin, 0.5 + margin)
	)


def test_estimate_needs_two_values_for_an_interval() -> None:
	assert estimate([]) == Estimate(0, None, None)
	assert estimate([1.0]) == Estimate(1, 1.0, None)


def test_labels_need_enough_games_and_an_interval_excluding_zero() -> None:
	assert label(Estimate(MIN_GAMES - 1, 0.4, Interval(0.2, 0.6)), MIN_GAMES) == ("too_few_games")
	assert label(Estimate(MIN_GAMES, 0.4, Interval(0.2, 0.6)), MIN_GAMES) == "strong"
	assert label(Estimate(MIN_GAMES, -0.4, Interval(-0.6, -0.2)), MIN_GAMES) == "needs_work"
	assert label(Estimate(MIN_GAMES, 0.1, Interval(-0.1, 0.3)), MIN_GAMES) == (
		"no_clear_difference"
	)
	assert label(Estimate(MIN_GAMES, 0.1, None), MIN_GAMES) == "too_few_games"


def test_result_stats_counts_draws_as_half_and_skips_missing_ratings_for_performance() -> None:
	games = [
		GameOutcome("win", 1500, 1500),
		GameOutcome("draw", 1500, 1500),
		GameOutcome("loss", 1500, 1500),
		GameOutcome("win", None, 1500),
	]
	stats = result_stats(games, MIN_GAMES)
	assert (stats.games, stats.wins, stats.draws, stats.losses) == (4, 2, 1, 1)
	assert stats.win_rate == 0.5
	assert stats.score.mean == pytest.approx(2.5 / 4)
	assert stats.performance.n == 3
	assert stats.performance.mean == pytest.approx(0.0)
	assert stats.label == "too_few_games"


def test_consistent_overperformance_is_strong() -> None:
	games = [GameOutcome("win", 1500, 1500 + 10 * index) for index in range(8)]
	games += [GameOutcome("draw", 1500, 1700), GameOutcome("win", 1500, 1600)]
	stats = result_stats(games, MIN_GAMES)
	assert stats.label == "strong"


def test_empty_group() -> None:
	stats = result_stats([], MIN_GAMES)
	assert (stats.games, stats.win_rate, stats.score.mean) == (0, 0.0, None)


def test_many_games_without_a_clear_difference() -> None:
	# Alternating wins and losses against equal opponents: 0 on average, interval around 0.
	games = [GameOutcome("win" if index % 2 else "loss", 1500, 1500) for index in range(120)]
	assert result_stats(games, MIN_GAMES).label == "no_clear_difference"


def test_rating_gap_inverts_the_expected_score_and_is_capped() -> None:
	assert rating_gap(0.5) == pytest.approx(0)
	assert rating_gap(expected_score(1900, 1500)) == pytest.approx(400)
	assert rating_gap(expected_score(1500, 1900)) == pytest.approx(-400)
	assert (rating_gap(0.0), rating_gap(1.0)) == (-800, 800)
	assert rating_gap(0.9999) == 800


def test_rating_difference_converts_performance_and_its_interval() -> None:
	# Against equal opponents (expected 0.5), scoring 10/11 is playing 400 points above.
	performance = Estimate(12, 10 / 11 - 0.5, Interval(-0.1, 0.45))
	result = rating_difference(performance, [0.5] * 12)
	assert result.n == 12
	assert result.mean == pytest.approx(400)
	assert result.interval is not None
	assert result.interval.low == pytest.approx(rating_gap(0.4))
	assert result.interval.high == pytest.approx(rating_gap(0.95))
	assert result.interval.low < 0 < result.interval.high


def test_rating_difference_is_empty_without_rated_games() -> None:
	assert rating_difference(Estimate(0, None, None), []) == Estimate(0, None, None)
	stats = result_stats([GameOutcome("win", None, 1500)], MIN_GAMES)
	assert stats.rating_difference == Estimate(0, None, None)


def test_rating_difference_of_equal_results_is_zero() -> None:
	games = [GameOutcome(result, 1500, 1500) for result in ("win", "draw", "loss")]
	stats = result_stats(games, MIN_GAMES)
	assert stats.rating_difference.n == 3
	assert stats.rating_difference.mean == pytest.approx(0)
