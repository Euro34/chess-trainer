"""Shared fixtures: each test gets its own content directory and SQLite file."""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from app.modules.openings.content.catalog import Catalog, load_catalog
from tests.content_tree import ContentTree

MISSING_ENGINE = "/nonexistent/stockfish"

type ClientFactory = Callable[..., TestClient]
type CatalogFactory = Callable[[Callable[[ContentTree], None]], Catalog]


@pytest.fixture
def make_settings(tmp_path: Path) -> Callable[..., Settings]:
	"""Build settings that point at temporary paths; keyword arguments override fields."""
	content_dir = ContentTree(tmp_path / "content").write()

	def build(**overrides: object) -> Settings:
		values: dict[str, object] = {
			"content_dir": content_dir,
			"database_url": f"sqlite:///{tmp_path / 'test.db'}",
			"engine_path": MISSING_ENGINE,
			# Never let the owner's real contact from .env reach test requests or test output.
			"chesscom_contact": "",
		}
		values.update(overrides)
		return Settings.model_validate(values)

	return build


@pytest.fixture
def make_client(make_settings: Callable[..., Settings]) -> Iterator[ClientFactory]:
	"""Start an app (running its lifespan) with the given setting overrides."""
	clients: list[TestClient] = []

	def build(app_hook: Callable[[FastAPI], None] | None = None, **overrides: object) -> TestClient:
		app = create_app(make_settings(**overrides))
		if app_hook:
			app_hook(app)
		client = TestClient(app, raise_server_exceptions=False)
		client.__enter__()
		clients.append(client)
		return client

	yield build
	for client in clients:
		client.__exit__(None, None, None)


@pytest.fixture
def make_catalog(tmp_path: Path) -> CatalogFactory:
	"""Load the test content after a change to it."""

	def build(change: Callable[[ContentTree], None]) -> Catalog:
		tree = ContentTree(tmp_path / "play-content")
		change(tree)
		result = load_catalog(tree.write())
		assert not result.errors, result.errors
		return result.catalog

	return build
