"""Alembic environment. target_metadata lists every model, so revisions can be compared."""

from alembic import context
from sqlalchemy import engine_from_config, pool

# Importing the model modules registers their tables on Base.metadata.
import app.modules.game_analysis.models
import app.modules.openings.models
import app.modules.progress.models
import app.modules.settings.models  # noqa: F401
from app.core.config import get_settings
from app.core.database import Base

config = context.config
# The app passes the URL explicitly; the command line falls back to the environment.
url = config.get_main_option("sqlalchemy.url") or get_settings().database_url
config.set_main_option("sqlalchemy.url", url)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
	"""Emit SQL to stdout instead of connecting."""
	context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
	with context.begin_transaction():
		context.run_migrations()


def run_migrations_online() -> None:
	"""Apply migrations over a live connection."""
	connectable = engine_from_config(
		config.get_section(config.config_ini_section, {}),
		prefix="sqlalchemy.",
		poolclass=pool.NullPool,
	)
	with connectable.connect() as connection:
		# SQLite cannot ALTER most things in place; batch mode rebuilds tables instead.
		context.configure(
			connection=connection, target_metadata=target_metadata, render_as_batch=True
		)
		with context.begin_transaction():
			context.run_migrations()


if context.is_offline_mode():
	run_migrations_offline()
else:
	run_migrations_online()
