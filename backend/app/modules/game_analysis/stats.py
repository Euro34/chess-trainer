"""Result statistics with honest uncertainty. Pure functions, no database or web types.

Intervals use the normal approximation (mean +/- 1.96 standard errors). With few games this
is rough, which is one reason labels need a minimum number of games.
"""

import math
import statistics
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

# 1.96 standard errors either side of the mean cover about 95% under the normal approximation.
Z_95 = 1.96
ELO_SCALE = 400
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
	"""A mean over n values, with its interval when there are at least two values."""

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
	label: Label


def expected_score(my_rating: int, opponent_rating: int) -> float:
	"""The Elo expected score of the first player."""
	return 1 / (1 + 10 ** ((opponent_rating - my_rating) / ELO_SCALE))


def estimate(values: Sequence[float]) -> Estimate:
	"""Mean and 95% interval (normal approximation; none for fewer than two values)."""
	if not values:
		return Estimate(0, None, None)
	mean = statistics.fmean(values)
	if len(values) < 2:
		return Estimate(len(values), mean, None)
	margin = Z_95 * statistics.stdev(values) / math.sqrt(len(values))
	return Estimate(len(values), mean, Interval(mean - margin, mean + margin))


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
	differences = [
		SCORES[game.result] - expected_score(game.my_rating, game.opponent_rating)
		for game in games
		if game.my_rating is not None and game.opponent_rating is not None
	]
	performance = estimate(differences)
	return ResultStats(
		games=len(games),
		wins=wins,
		draws=draws,
		losses=len(games) - wins - draws,
		win_rate=wins / len(games) if games else 0.0,
		score=estimate(scores),
		performance=performance,
		label=label(performance, min_games),
	)
