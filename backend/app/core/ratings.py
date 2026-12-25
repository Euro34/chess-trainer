"""Ratings, as training modules see them.

A module scores its own games from 0 to 1 and asks a `RatingBook` to record them. What is rated
is named by `item_type` + `item_id` like all progress, e.g. `random_opening` / `white`, so new
modules (tactics, endgames) need no change to the rating code.
"""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class RatingChange:
	"""What one game did to a rating."""

	before: int
	after: int
	# Rated games of this item so far, with this one.
	games: int


class RatingBook(Protocol):
	"""Keeps one rating per item."""

	def record(
		self, item_type: str, item_id: str, game_key: str, score: float, start_rating: int | None
	) -> RatingChange:
		"""Rate a game scored from 0 to 1. The same `game_key` counts only once.

		`start_rating` is where the item's first game begins; later games ignore it.
		"""
		...
