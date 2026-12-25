"""Result statistics with honest uncertainty. Pure functions, no database or web types.

Intervals are 95% Wilson score intervals. Unlike mean +/- 1.96 standard errors, they stay
between 0 and 1 and stay wide for a few games that all ended the same way.
"""

import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

# The standard normal value that leaves 2.5% on each side: used for 95% Wilson intervals.
Z_95 = 1.96
ELO_SCALE = 400
# A perfect or zero score has no finite Elo gap; like the FIDE table, stop at 800 points.
RATING_GAP_CAP = 800
SCORES = {"win": 1.0, "draw": 0.5, "loss": 0.0}
# "too_few_games": under the minimum; "no_clear_difference": enough games, but the interval
# still includes 0, so the results cannot be told apart from what the ratings predict.
Label = Literal["strong", "needs_work", "too_few_games", "no_clear_difference"]


@dataclass(frozen=True)
class Interval:
	"""A 95% interval."""

	low: float
	high: float


@dataclass(frozen=True)
class Estimate:
	"""A mean over n values with its interval; both are None without values."""

	n: int
	mean: float | None
	interval: Interval | None


@dataclass(frozen=True)
class GameOutcome:
	"""What the statistics need from one game."""

	result: str
	my_rating: int | None
	opponent_rating: int | None


@dataclass(frozen=True)
class ResultStats:
	"""Results of a group of games."""

	games: int
	wins: int
	draws: int
	losses: int
	win_rate: float
	score: Estimate
	# Mean of (actual score - Elo expected score), over games with both ratings.
	performance: Estimate
	# The same, as Elo points: about my performance rating minus my own rating.
	rating_difference: Estimate
	label: Label


def expected_score(my_rating: int, opponent_rating: int) -> float:
	"""The Elo expected score of the first player."""
	return 1 / (1 + 10 ** ((opponent_rating - my_rating) / ELO_SCALE))


def rating_gap(score: float) -> float:
	"""The rating difference whose Elo expected score is this score, capped either side."""
	if score <= 0:
		return -RATING_GAP_CAP
	if score >= 1:
		return RATING_GAP_CAP
	gap = -ELO_SCALE * math.log10(1 / score - 1)
	return max(-RATING_GAP_CAP, min(RATING_GAP_CAP, gap))


def rating_difference(performance: Estimate, expected: Sequence[float]) -> Estimate:
	"""Performance against expectation in Elo points, with its interval.

	The rating gap that predicts the expected score plus the performance, minus the gap that
	predicts the expected score alone. The conversion only grows, so the interval keeps its
	sign and the labels mean the same in points as in score.
	"""
	if performance.mean is None or not expected:
		return Estimate(0, None, None)
	base = statistics.fmean(expected)

	def points(difference: float) -> float:
		return rating_gap(base + difference) - rating_gap(base)

	interval = performance.interval
	return Estimate(
		performance.n,
		points(performance.mean),
		None if interval is None else Interval(points(interval.low), points(interval.high)),
	)


def score_estimate(scores: Sequence[float]) -> Estimate:
	"""Mean score and its 95% Wilson interval.

	Wilson assumes only wins and losses. Draws make scores vary less than that, so with draws
	the interval is slightly too wide, never too narrow for that reason.
	"""
	n = len(scores)
	if n == 0:
		return Estimate(0, None, None)
	mean = statistics.fmean(scores)
	weight = Z_95**2 / n
	center = (mean + weight / 2) / (1 + weight)
	margin = math.sqrt(weight * (mean * (1 - mean) + weight / 4)) / (1 + weight)
	return Estimate(n, mean, Interval(max(0.0, center - margin), min(1.0, center + margin)))


def performance_estimate(scores: Sequence[float], expected: Sequence[float]) -> Estimate:
	"""Mean of (score - expected score): the score estimate, moved down by the mean expected.

	Only the results are uncertain; the expected scores are fixed by the ratings.
	"""
	score = score_estimate(scores)
	if score.mean is None or score.interval is None:
		return score
	base = statistics.fmean(expected)
	return Estimate(
		score.n,
		score.mean - base,
		Interval(score.interval.low - base, score.interval.high - base),
	)


def label(performance: Estimate, min_games: int) -> Label:
	"""Strong or Needs work only with enough games and an interval that excludes 0."""
	interval = performance.interval
	if performance.n < min_games or interval is None:
		return "too_few_games"
	if interval.low > 0:
		return "strong"
	if interval.high < 0:
		return "needs_work"
	return "no_clear_difference"


def result_stats(games: Sequence[GameOutcome], min_games: int) -> ResultStats:
	"""Counts, win rate, score and performance against expectation."""
	wins = sum(1 for game in games if game.result == "win")
	draws = sum(1 for game in games if game.result == "draw")
	scores = [SCORES[game.result] for game in games]
	rated = [
		(SCORES[game.result], expected_score(game.my_rating, game.opponent_rating))
		for game in games
		if game.my_rating is not None and game.opponent_rating is not None
	]
	expected = [prediction for _, prediction in rated]
	performance = performance_estimate([actual for actual, _ in rated], expected)
	return ResultStats(
		games=len(games),
		wins=wins,
		draws=draws,
		losses=len(games) - wins - draws,
		win_rate=wins / len(games) if games else 0.0,
		score=score_estimate(scores),
		performance=performance,
		rating_difference=rating_difference(performance, expected),
		label=label(performance, min_games),
	)
