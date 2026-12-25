"""Recording attempts, scheduling reviews with FSRS, and summarising progress."""

from datetime import datetime

from fsrs import Card, Rating, Scheduler, State

from app.core.clock import Clock
from app.core.errors import AppError
from app.core.items import ItemInfo, ItemRegistry

from .models import Attempt, ReviewState
from .repository import ProgressRepository
from .scheduling import AttemptOutcome, rating_for
from .schemas import (
	AttemptIn,
	AttemptOut,
	AttemptResult,
	ItemProgressOut,
	ItemStatus,
	ProgressSummary,
	RatingName,
	ResetResult,
	ReviewQueue,
)

HTTP_NOT_FOUND = 404
RECENT_ATTEMPTS = 10
RATING_NAMES: dict[int, RatingName] = {
	Rating.Again: "again",
	Rating.Hard: "hard",
	Rating.Good: "good",
	Rating.Easy: "easy",
}


class ProgressService:
	"""The progress rules. Items are checked against the content through the registry."""

	def __init__(
		self,
		repository: ProgressRepository,
		items: ItemRegistry,
		scheduler: Scheduler,
		clock: Clock,
	) -> None:
		self._repo = repository
		self._items = items
		self._scheduler = scheduler
		self._clock = clock

	def record_attempt(self, attempt_in: AttemptIn) -> AttemptResult:
		"""Store the attempt and, unless it was Learn, review the item's FSRS card."""
		info = self._items.describe(attempt_in.item_type, attempt_in.item_id)
		if info is None:
			raise AppError(
				HTTP_NOT_FOUND,
				"item_not_found",
				f"No {attempt_in.item_type} '{attempt_in.item_id}' in the content.",
			)
		now = self._clock()
		outcome = AttemptOutcome(
			attempt_in.mode, attempt_in.mistakes, attempt_in.hints_used, attempt_in.failed
		)
		rating = rating_for(outcome)
		attempt = Attempt(
			item_type=info.item_type,
			item_id=info.item_id,
			mode=attempt_in.mode,
			mistakes=attempt_in.mistakes,
			hints_used=attempt_in.hints_used,
			failed=attempt_in.failed,
			rating=int(rating) if rating is not None else None,
			completed_at=now,
		)
		self._repo.add_attempt(attempt)
		if rating is not None:
			self._review(info, rating, now)
		self._repo.commit()
		progress = self._item_progress(info, now)
		return AttemptResult(attempt=_attempt_out(attempt, info), progress=progress)

	def summary(self) -> ProgressSummary:
		"""Every item with progress, the counts, and the latest attempts."""
		now = self._clock()
		items = self._all_progress(now)
		recent = [
			_attempt_out(attempt, info)
			for attempt in self._repo.recent_attempts(RECENT_ATTEMPTS)
			if (info := self._items.describe(attempt.item_type, attempt.item_id)) is not None
		]
		return ProgressSummary(
			items=items,
			due_count=sum(item.status == "due" for item in items),
			learned_count=sum(item.learned for item in items),
			recent=recent,
		)

	def review_queue(self) -> ReviewQueue:
		"""Items due now, and the time the next one becomes due."""
		now = self._clock()
		items = self._all_progress(now)
		due = [item for item in items if item.status == "due"]
		upcoming = [item.due for item in items if item.due is not None and item.due > now]
		return ReviewQueue(items=due, next_due_at=min(upcoming, default=None))

	def reset(self) -> ResetResult:
		"""Delete all progress. Settings and blocked replies are kept."""
		attempts, reviews, rated_games = self._repo.delete_all()
		self._repo.commit()
		return ResetResult(
			deleted_attempts=attempts, deleted_reviews=reviews, deleted_rated_games=rated_games
		)

	# --- helpers ---------------------------------------------------------------------------

	def _review(self, info: ItemInfo, rating: Rating, now: datetime) -> None:
		stored = self._repo.review_state(info.item_type, info.item_id)
		card = Card.from_json(stored.card_json) if stored else Card()
		card, _ = self._scheduler.review_card(card, rating, now)
		self._repo.save_review_state(
			ReviewState(
				item_type=info.item_type,
				item_id=info.item_id,
				card_json=card.to_json(),
				state=int(card.state),
				due=card.due,
				last_review=now,
				reviews=(stored.reviews if stored else 0) + 1,
			)
		)

	def _all_progress(self, now: datetime) -> list[ItemProgressOut]:
		states = {(s.item_type, s.item_id): s for s in self._repo.review_states()}
		stats = self._repo.attempt_stats()
		last_ratings = self._last_ratings()
		keys = list(states) + [key for key in stats if key not in states]
		items: list[ItemProgressOut] = []
		for item_type, item_id in keys:
			info = self._items.describe(item_type, item_id)
			# Progress for content that was removed stays stored but is not shown.
			if info is None:
				continue
			count, last = stats.get((item_type, item_id), (0, None))
			items.append(
				_progress_out(
					info, states.get((item_type, item_id)), count, last, last_ratings, now
				)
			)
		return items

	def _item_progress(self, info: ItemInfo, now: datetime) -> ItemProgressOut:
		state = self._repo.review_state(info.item_type, info.item_id)
		count, last = self._repo.attempt_stats().get((info.item_type, info.item_id), (0, None))
		return _progress_out(info, state, count, last, self._last_ratings(), now)

	def _last_ratings(self) -> dict[tuple[str, str], RatingName]:
		return {key: RATING_NAMES[value] for key, value in self._repo.last_ratings().items()}


def _status(state: ReviewState | None, now: datetime) -> ItemStatus:
	if state is None:
		return "new"
	if state.due <= now:
		return "due"
	if state.state == State.Review:
		return "learned"
	return "learning"


def _progress_out(
	info: ItemInfo,
	state: ReviewState | None,
	attempts: int,
	last_attempt_at: datetime | None,
	last_ratings: dict[tuple[str, str], RatingName],
	now: datetime,
) -> ItemProgressOut:
	return ItemProgressOut(
		**_ref(info),
		status=_status(state, now),
		learned=state is not None and state.state == State.Review,
		due=state.due if state else None,
		attempts=attempts,
		last_attempt_at=last_attempt_at,
		last_rating=last_ratings.get((info.item_type, info.item_id)),
	)


def _ref(info: ItemInfo) -> dict[str, str]:
	return {
		"item_type": info.item_type,
		"item_id": info.item_id,
		"title": info.title,
		"group_id": info.group_id,
		"group_title": info.group_title,
	}


def _attempt_out(attempt: Attempt, info: ItemInfo) -> AttemptOut:
	# model_validate checks the stored mode against AttemptMode.
	return AttemptOut.model_validate(
		{
			**_ref(info),
			"id": attempt.id,
			"mode": attempt.mode,
			"mistakes": attempt.mistakes,
			"hints_used": attempt.hints_used,
			"failed": attempt.failed,
			"rating": RATING_NAMES[attempt.rating] if attempt.rating is not None else None,
			"completed_at": attempt.completed_at,
		}
	)
