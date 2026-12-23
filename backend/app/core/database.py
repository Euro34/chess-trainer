"""Database engine and migrations. The database holds user data only, never course content."""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

BACKEND_ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = BACKEND_ROOT / "migrations"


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
