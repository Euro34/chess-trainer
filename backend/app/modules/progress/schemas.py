"""Request and response models of the progress API."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from .scheduling import AttemptMode

# Generous limits that no real attempt reaches; they only reject nonsense input.
MAX_COUNT = 500
MAX_ID_LENGTH = 200

type RatingName = Literal["again", "hard", "good", "easy"]
type ItemStatus = Literal["new", "learning", "due", "learned"]


class AttemptIn(BaseModel):
	"""A finished attempt, reported by the trainer."""

	item_type: Annotated[str, Field(min_length=1, max_length=32)]
	item_id: Annotated[str, Field(min_length=1, max_length=MAX_ID_LENGTH)]
	mode: AttemptMode
	mistakes: Annotated[int, Field(ge=0, le=MAX_COUNT)]
	hints_used: Annotated[int, Field(ge=0, le=MAX_COUNT)]
	failed: bool


class ItemRef(BaseModel):
	"""An item with the names to show for it."""

	item_type: str
	item_id: str
	title: str
	group_id: str
	group_title: str


class AttemptOut(ItemRef):
	"""A stored attempt."""

	id: int
	mode: AttemptMode
	mistakes: int
	hints_used: int
	failed: bool
	# None when the attempt did not affect scheduling (Learn mode).
	rating: RatingName | None
	completed_at: datetime


class ItemProgressOut(ItemRef):
	"""Where one item stands.

	new: no scheduled review yet (only Learn, or never practised). learning: in FSRS's short
	learning steps. due: a review is due now. learned: in long-term review and not due.
	"""

	status: ItemStatus
	# FSRS has moved the item to long-term review (it stays learned when a review is due).
	learned: bool
	due: datetime | None
	attempts: int
	last_attempt_at: datetime | None
	last_rating: RatingName | None


class AttemptResult(BaseModel):
	"""The stored attempt and the item's new standing."""

	attempt: AttemptOut
	progress: ItemProgressOut


class ProgressSummary(BaseModel):
	"""Everything the dashboard and the course pages need."""

	# Items with any attempt or review, earliest due first, then the rest.
	items: list[ItemProgressOut]
	due_count: int
	learned_count: int
	recent: list[AttemptOut]


class ReviewQueue(BaseModel):
	"""Items due now, earliest due first, and when the next one becomes due."""

	items: list[ItemProgressOut]
	next_due_at: datetime | None


class ResetResult(BaseModel):
	"""How much was removed."""

	deleted_attempts: int
	deleted_reviews: int
	deleted_rated_games: int


class RatingPoint(BaseModel):
	"""One rated game."""

	rating: int
	# How well the game went, 0 to 1.
	score: float
	completed_at: datetime


class RatingOut(BaseModel):
	"""One rating. It compares the user's own games only, not players or sites."""

	item_type: str
	item_id: str
	rating: int
	start_rating: int
	games: int
	# The latest games, oldest first.
	history: list[RatingPoint]
