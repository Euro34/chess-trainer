"""Database engine and migrations. The database holds user data only, never course content."""

import logging
from datetime import UTC, datetime
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import DateTime, Dialect, Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.types import TypeDecorator

logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = BACKEND_ROOT / "migrations"


class Base(DeclarativeBase):
	"""Base class of every table. Models register here so Alembic can compare them."""


class UtcDateTime(TypeDecorator[datetime]):
	"""A UTC timestamp. SQLite stores no time zone, so values are normalised both ways."""

	impl = DateTime
	cache_ok = True

	def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
		"""Store as naive UTC; refuse naive input, whose time zone would be a guess."""
		if value is None:
			return None
		if value.tzinfo is None:
			raise ValueError("UtcDateTime needs a time-zone-aware datetime")
		return value.astimezone(UTC).replace(tzinfo=None)

	def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
		"""Read back as an aware UTC datetime."""
		return value.replace(tzinfo=UTC) if value is not None else None


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
	"""Sessions for request handlers. Objects stay usable after commit (no lazy reloads)."""
	return sessionmaker(engine, expire_on_commit=False)


def create_db_engine(database_url: str) -> Engine:
	"""Create the SQLAlchemy engine for the configured database."""
	return create_engine(database_url)


def run_migrations(database_url: str) -> None:
	"""Bring the database schema up to the latest Alembic revision."""
	config = Config()
	config.set_main_option("script_location", str(MIGRATIONS_DIR))
	config.set_main_option("sqlalchemy.url", database_url)
	command.upgrade(config, "head")


def is_database_reachable(engine: Engine) -> bool:
	"""Return True when a trivial query succeeds."""
	try:
		with engine.connect() as connection:
			connection.execute(text("SELECT 1"))
	except SQLAlchemyError:
		logger.exception("Database check failed")
		return False
	return True
