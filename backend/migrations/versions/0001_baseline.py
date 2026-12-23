"""Baseline: no tables yet. Progress tables arrive in Phase 4.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-22
"""

from collections.abc import Sequence

revision: str = "0001_baseline"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
	"""Nothing to create yet; this revision marks the starting point of the schema."""


def downgrade() -> None:
	"""Nothing to remove."""
