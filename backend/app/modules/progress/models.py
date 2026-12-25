"""Progress tables. They hold user data only and refer to content by item type and id."""

from datetime import datetime

from sqlalchemy import Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UtcDateTime

ITEM_TYPE_LENGTH = 32
ITEM_ID_LENGTH = 200
MODE_LENGTH = 16
GAME_KEY_LENGTH = 64


class Attempt(Base):
	"""One finished run through an item."""

	__tablename__ = "attempts"
	__table_args__ = (Index("ix_attempts_item", "item_type", "item_id"),)

	id: Mapped[int] = mapped_column(primary_key=True)
	item_type: Mapped[str] = mapped_column(String(ITEM_TYPE_LENGTH))
	item_id: Mapped[str] = mapped_column(String(ITEM_ID_LENGTH))
	mode: Mapped[str] = mapped_column(String(MODE_LENGTH))
	mistakes: Mapped[int]
	hints_used: Mapped[int]
	failed: Mapped[bool]
	# The FSRS rating (1 = Again ... 4 = Easy); None when the attempt did not count (Learn).
	rating: Mapped[int | None]
	completed_at: Mapped[datetime] = mapped_column(UtcDateTime, index=True)


class ReviewState(Base):
	"""The FSRS card of one item: when it is due and how well it is known."""

	__tablename__ = "review_states"

	item_type: Mapped[str] = mapped_column(String(ITEM_TYPE_LENGTH), primary_key=True)
	item_id: Mapped[str] = mapped_column(String(ITEM_ID_LENGTH), primary_key=True)
	# The whole card as fsrs serialises it; `state` and `due` repeat parts of it for queries.
	card_json: Mapped[str] = mapped_column(Text)
	state: Mapped[int]
	due: Mapped[datetime] = mapped_column(UtcDateTime, index=True)
	last_review: Mapped[datetime] = mapped_column(UtcDateTime)
	reviews: Mapped[int]


class RatingEvent(Base):
	"""One rated game. The latest event of an item holds its rating."""

	__tablename__ = "rating_events"
	__table_args__ = (
		UniqueConstraint("item_type", "item_id", "game_key", name="uq_rating_events_game"),
	)

	id: Mapped[int] = mapped_column(primary_key=True)
	item_type: Mapped[str] = mapped_column(String(ITEM_TYPE_LENGTH))
	item_id: Mapped[str] = mapped_column(String(ITEM_ID_LENGTH))
	# Chosen by the module that played the game; stops a repeated request from counting twice.
	game_key: Mapped[str] = mapped_column(String(GAME_KEY_LENGTH))
	# How well the game went, 0 to 1.
	score: Mapped[float]
	rating_before: Mapped[int]
	rating_after: Mapped[int]
	completed_at: Mapped[datetime] = mapped_column(UtcDateTime)
