"""Database access for progress. The only place that writes progress tables."""

from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .models import Attempt, RatingEvent, ReviewState


class ProgressRepository:
	"""Queries and writes on attempts and review states, within one session."""

	def __init__(self, session: Session) -> None:
		self._session = session

	def add_attempt(self, attempt: Attempt) -> None:
		"""Store a new attempt (committed by `commit`)."""
		self._session.add(attempt)

	def review_state(self, item_type: str, item_id: str) -> ReviewState | None:
		"""The card of one item, if it has been reviewed."""
		return self._session.get(ReviewState, (item_type, item_id))

	def save_review_state(self, state: ReviewState) -> None:
		"""Insert or update a card."""
		self._session.merge(state)

	def review_states(self) -> Sequence[ReviewState]:
		"""Every card, earliest due first."""
		return self._session.scalars(select(ReviewState).order_by(ReviewState.due)).all()

	def due_states(self, now: datetime) -> Sequence[ReviewState]:
		"""Cards due at `now`, earliest due first."""
		query = select(ReviewState).where(ReviewState.due <= now).order_by(ReviewState.due)
		return self._session.scalars(query).all()

	def recent_attempts(self, limit: int) -> Sequence[Attempt]:
		"""The latest attempts, newest first."""
		query = select(Attempt).order_by(Attempt.completed_at.desc(), Attempt.id.desc())
		return self._session.scalars(query.limit(limit)).all()

	def attempt_stats(self) -> dict[tuple[str, str], tuple[int, datetime]]:
		"""Per item: how many attempts and when the last one finished."""
		query = select(
			Attempt.item_type,
			Attempt.item_id,
			func.count(Attempt.id),
			func.max(Attempt.completed_at),
		).group_by(Attempt.item_type, Attempt.item_id)
		stats: dict[tuple[str, str], tuple[int, datetime]] = {}
		for item_type, item_id, count, last in self._session.execute(query):
			stats[(item_type, item_id)] = (count, last)
		return stats

	def last_ratings(self) -> dict[tuple[str, str], int]:
		"""Per item: the rating of its latest attempt that had one."""
		latest = (
			select(func.max(Attempt.id))
			.where(Attempt.rating.is_not(None))
			.group_by(Attempt.item_type, Attempt.item_id)
		)
		query = select(Attempt.item_type, Attempt.item_id, Attempt.rating).where(
			Attempt.id.in_(latest)
		)
		return {
			(item_type, item_id): rating
			for item_type, item_id, rating in self._session.execute(query)
			if rating is not None
		}

	def delete_all(self) -> tuple[int, int, int]:
		"""Remove every attempt, card and rated game; returns how many of each were removed."""
		attempts = self._count(Attempt)
		states = self._count(ReviewState)
		rated_games = self._count(RatingEvent)
		self._session.execute(delete(Attempt))
		self._session.execute(delete(ReviewState))
		self._session.execute(delete(RatingEvent))
		return attempts, states, rated_games

	def _count(self, model: type[Attempt] | type[ReviewState] | type[RatingEvent]) -> int:
		return self._session.scalar(select(func.count()).select_from(model)) or 0

	def commit(self) -> None:
		"""Make the changes permanent."""
		self._session.commit()
