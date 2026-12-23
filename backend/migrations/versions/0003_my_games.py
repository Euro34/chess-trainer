"""My Games: imported games, engine results, position evaluations and the HTTP cache.

Revision ID: 0003_my_games
Revises: 0002_progress
Create Date: 2026-12-23
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from app.core.database import UtcDateTime

revision: str = "0003_my_games"
down_revision: str | None = "0002_progress"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
	"""Create the My Games tables."""
	op.create_table(
		"game_players",
		sa.Column("username", sa.String(50), primary_key=True),
		sa.Column("source", sa.String(32), nullable=False),
		sa.Column("last_import_at", UtcDateTime(), nullable=False),
		sa.Column("data_updated_at", UtcDateTime(), nullable=True),
		sa.Column("requested_count", sa.Integer(), nullable=False),
		sa.Column("time_class", sa.String(32), nullable=False),
		sa.Column("rated_only", sa.Boolean(), nullable=False),
		sa.Column("found", sa.Integer(), nullable=False),
		sa.Column("skipped_json", sa.Text(), nullable=False),
		sa.Column("rated_unknown", sa.Integer(), nullable=False),
	)
	op.create_table(
		"imported_games",
		sa.Column("id", sa.Integer(), primary_key=True),
		sa.Column("username", sa.String(50), nullable=False),
		sa.Column("url", sa.String(300), nullable=False),
		sa.Column("end_time", UtcDateTime(), nullable=False),
		sa.Column("my_color", sa.String(32), nullable=False),
		sa.Column("my_rating", sa.Integer(), nullable=True),
		sa.Column("opponent", sa.String(50), nullable=False),
		sa.Column("opponent_rating", sa.Integer(), nullable=True),
		sa.Column("result", sa.String(32), nullable=False),
		sa.Column("termination", sa.String(32), nullable=False),
		sa.Column("time_class", sa.String(32), nullable=False),
		sa.Column("time_control", sa.String(32), nullable=False),
		sa.Column("rated", sa.Boolean(), nullable=True),
		sa.Column("moves_uci", sa.Text(), nullable=False),
		sa.Column("analysed_nodes", sa.Integer(), nullable=True),
		sa.Column("eval_ply", sa.Integer(), nullable=True),
		sa.Column("eval_cp", sa.Integer(), nullable=True),
		sa.Column("eval_mate", sa.Integer(), nullable=True),
		sa.UniqueConstraint("username", "url", name="uq_imported_games_username_url"),
	)
	op.create_index("ix_imported_games_username", "imported_games", ["username"])
	op.create_index("ix_imported_games_end_time", "imported_games", ["end_time"])
	op.create_table(
		"game_mistakes",
		sa.Column("id", sa.Integer(), primary_key=True),
		sa.Column("game_id", sa.Integer(), sa.ForeignKey("imported_games.id"), nullable=False),
		sa.Column("ply", sa.Integer(), nullable=False),
		sa.Column("position_key", sa.String(100), nullable=False),
		sa.Column("fen_before", sa.String(100), nullable=False),
		sa.Column("uci", sa.String(5), nullable=False),
		sa.Column("san", sa.String(10), nullable=False),
		sa.Column("best_uci", sa.String(5), nullable=True),
		sa.Column("best_san", sa.String(10), nullable=True),
		sa.Column("loss_cp", sa.Integer(), nullable=False),
	)
	op.create_index("ix_game_mistakes_game_id", "game_mistakes", ["game_id"])
	op.create_table(
		"position_evals",
		sa.Column("position_key", sa.String(100), primary_key=True),
		sa.Column("nodes", sa.Integer(), primary_key=True),
		sa.Column("score_cp", sa.Integer(), nullable=False),
		sa.Column("mate", sa.Integer(), nullable=True),
		sa.Column("best_uci", sa.String(5), nullable=True),
	)
	op.create_table(
		"http_cache",
		sa.Column("url", sa.String(300), primary_key=True),
		sa.Column("etag", sa.String(300), nullable=True),
		sa.Column("last_modified", sa.String(64), nullable=True),
		sa.Column("body", sa.LargeBinary(), nullable=False),
		sa.Column("fetched_at", UtcDateTime(), nullable=False),
	)


def downgrade() -> None:
	"""Drop the My Games tables."""
	op.drop_table("http_cache")
	op.drop_table("position_evals")
	op.drop_index("ix_game_mistakes_game_id", table_name="game_mistakes")
	op.drop_table("game_mistakes")
	op.drop_index("ix_imported_games_end_time", table_name="imported_games")
	op.drop_index("ix_imported_games_username", table_name="imported_games")
	op.drop_table("imported_games")
	op.drop_table("game_players")
