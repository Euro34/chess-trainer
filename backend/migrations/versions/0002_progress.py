"""Progress: attempts, FSRS review states and user settings.

Revision ID: 0002_progress
Revises: 0001_baseline
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.database import UtcDateTime

revision: str = "0002_progress"
down_revision: str | None = "0001_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
	"""Create the progress and settings tables."""
	op.create_table(
		"attempts",
		sa.Column("id", sa.Integer(), primary_key=True),
		sa.Column("item_type", sa.String(32), nullable=False),
		sa.Column("item_id", sa.String(200), nullable=False),
		sa.Column("mode", sa.String(16), nullable=False),
		sa.Column("mistakes", sa.Integer(), nullable=False),
		sa.Column("hints_used", sa.Integer(), nullable=False),
		sa.Column("failed", sa.Boolean(), nullable=False),
		sa.Column("rating", sa.Integer(), nullable=True),
		sa.Column("completed_at", UtcDateTime(), nullable=False),
	)
	op.create_index("ix_attempts_item", "attempts", ["item_type", "item_id"])
	op.create_index("ix_attempts_completed_at", "attempts", ["completed_at"])
	op.create_table(
		"review_states",
		sa.Column("item_type", sa.String(32), primary_key=True),
		sa.Column("item_id", sa.String(200), primary_key=True),
		sa.Column("card_json", sa.Text(), nullable=False),
		sa.Column("state", sa.Integer(), nullable=False),
		sa.Column("due", UtcDateTime(), nullable=False),
		sa.Column("last_review", UtcDateTime(), nullable=False),
		sa.Column("reviews", sa.Integer(), nullable=False),
	)
	op.create_index("ix_review_states_due", "review_states", ["due"])
	op.create_table(
		"user_settings",
		sa.Column("id", sa.Integer(), primary_key=True),
		sa.Column("board_theme", sa.String(16), nullable=False),
		sa.Column("sound", sa.Boolean(), nullable=False),
		sa.Column("animation_speed", sa.String(16), nullable=False),
	)


def downgrade() -> None:
	"""Drop the progress and settings tables."""
	op.drop_table("user_settings")
	op.drop_index("ix_review_states_due", table_name="review_states")
	op.drop_table("review_states")
	op.drop_index("ix_attempts_completed_at", table_name="attempts")
	op.drop_index("ix_attempts_item", table_name="attempts")
	op.drop_table("attempts")
