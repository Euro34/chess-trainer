"""Elo-style ratings with their history.

Every game is treated as a match against an opponent of fixed strength (`par`): a score better
than expected raises the rating, a worse one lowers it. The numbers are only comparable with
each other, not with ratings from chess sites.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.clock import Clock
from app.core.errors import AppError
from app.core.ratings import RatingChange

from .models import RatingEvent
from .schemas import RatingOut, RatingPoint

HTTP_CONFLICT = 409
MIN_RATING = 100
# The scale of the Elo formula: this many points more mean ten times better odds.
ELO_SCALE = 400
# How many of the latest games the history shows.
HISTORY_LENGTH = 50


@dataclass(frozen=True)
class RatingRules:
	"""How fast ratings move (configuration `RATING_*`)."""

	# At this rating half of the points are expected.
	par: int
	k_new: int
	k: int
	# The first games of an item use `k_new`, to find the right level quickly.
	new_games: int


def expected_score(rating: int, rules: RatingRules) -> float:
	"""The score (0 to 1) that would leave this rating unchanged."""
	return float(1 / (1 + 10 ** ((rules.par - rating) / ELO_SCALE)))


def rating_after(rating: int, games_before: int, score: float, rules: RatingRules) -> int:
	"""The rating after one more game."""
	k = rules.k_new if games_before < rules.new_games else rules.k
	return max(MIN_RATING, round(rating + k * (score - expected_score(rating, rules))))


class SqlRatingBook:
	"""Ratings in the database: one row per rated game."""

	def __init__(self, session: Session, clock: Clock, rules: RatingRules) -> None:
		self._session = session
		self._clock = clock
		self._rules = rules

	def record(
		self, item_type: str, item_id: str, game_key: str, score: float, start_rating: int | None
	) -> RatingChange:
		"""Rate a game, or repeat the answer if it was rated before."""
		events = self._events(item_type, item_id)
		for number, event in enumerate(events, start=1):
			if event.game_key == game_key:
				return RatingChange(event.rating_before, event.rating_after, number)
		before = events[-1].rating_after if events else start_rating
		if before is None:
			raise AppError(
				HTTP_CONFLICT, "start_rating_needed", "Choose a start rating for the first game."
			)
		after = rating_after(before, len(events), score, self._rules)
		self._session.add(
			RatingEvent(
				item_type=item_type,
				item_id=item_id,
				game_key=game_key,
				score=score,
				rating_before=before,
				rating_after=after,
				completed_at=self._clock(),
			)
		)
		self._session.commit()
		return RatingChange(before, after, len(events) + 1)

	def ratings(self) -> list[RatingOut]:
		"""Every item with rated games: its rating and the latest games."""
		items = select(RatingEvent.item_type, RatingEvent.item_id).distinct()
		ratings = []
		for item_type, item_id in sorted((row[0], row[1]) for row in self._session.execute(items)):
			events = self._events(item_type, item_id)
			ratings.append(
				RatingOut(
					item_type=item_type,
					item_id=item_id,
					rating=events[-1].rating_after,
					games=len(events),
					start_rating=events[0].rating_before,
					history=[
						RatingPoint(
							rating=event.rating_after,
							score=event.score,
							completed_at=event.completed_at,
						)
						for event in events[-HISTORY_LENGTH:]
					],
				)
			)
		return ratings

	def _events(self, item_type: str, item_id: str) -> Sequence[RatingEvent]:
		query = select(RatingEvent).where(
			RatingEvent.item_type == item_type, RatingEvent.item_id == item_id
		)
		return self._session.scalars(query.order_by(RatingEvent.id)).all()
