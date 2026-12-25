"""Migrations run at startup and leave a versioned schema."""

from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import create_engine, text

import app.modules.openings.models
import app.modules.progress.models
import app.modules.settings.models  # noqa: F401  (registers the tables)
from app.core.database import Base
from tests.conftest import ClientFactory


def test_startup_applies_migrations(make_client: ClientFactory, tmp_path: Path) -> None:
	make_client()

	engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
	with engine.connect() as connection:
		revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
	engine.dispose()
	assert revision == "0004_random_play"


def test_models_match_the_migrations(make_client: ClientFactory, tmp_path: Path) -> None:
	"""A model changed without a migration (or the reverse) shows up as a difference."""
	make_client()

	engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
	with engine.connect() as connection:
		differences = compare_metadata(MigrationContext.configure(connection), Base.metadata)
	engine.dispose()
	assert differences == []


def test_openapi_schema_is_served_under_api(make_client: ClientFactory) -> None:
	response = make_client().get("/api/openapi.json")

	assert response.status_code == 200
	schema = response.json()
	assert "/api/health" in schema["paths"]
	assert "ErrorResponse" in schema["components"]["schemas"]
	assert "HTTPValidationError" not in schema["components"]["schemas"]
