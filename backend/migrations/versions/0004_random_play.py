"""Random opening play: rated games and the replies the bot must not play.

Revision ID: 0004_random_play
Revises: 0003_my_games
Create Date: 2026-12-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.database import UtcDateTime

revision: str = "0004_random_play"
down_revision: str | None = "0003_my_games"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
	"""Create the tables."""
	op.create_table(
		"rating_events",
		sa.Column("id", sa.Integer(), primary_key=True),
		sa.Column("item_type", sa.String(32), nullable=False),
		sa.Column("item_id", sa.String(200), nullable=False),
		sa.Column("game_key", sa.String(64), nullable=False),
		sa.Column("score", sa.Double(), nullable=False),
		sa.Column("rating_before", sa.Integer(), nullable=False),
		sa.Column("rating_after", sa.Integer(), nullable=False),
		sa.Column("completed_at", UtcDateTime(), nullable=False),
		sa.UniqueConstraint("item_type", "item_id", "game_key", name="uq_rating_events_game"),
	)
	op.create_table(
		"blocked_replies",
		sa.Column("id", sa.Integer(), primary_key=True),
		sa.Column("side", sa.String(5), nullable=False),
		sa.Column("moves", sa.Text(), nullable=False),
		sa.Column("position_key", sa.String(100), nullable=True),
		sa.Column("uci", sa.String(5), nullable=True),
		sa.Column("opening", sa.String(200), nullable=True),
	)


def downgrade() -> None:
	"""Remove the tables."""
	op.drop_table("blocked_replies")
	op.drop_table("rating_events")
