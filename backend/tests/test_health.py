"""GET /api/health."""

import shutil
from pathlib import Path

import pytest

from app.core.config import Settings
from tests.conftest import ClientFactory

DEFAULT_ENGINE_PATH = Settings.model_fields["engine_path"].default


def test_reports_degraded_when_engine_is_missing(make_client: ClientFactory) -> None:
	response = make_client().get("/api/health")

	assert response.status_code == 200
	body = response.json()
	assert body["status"] == "degraded"
	assert body["database"] == {"ok": True, "detail": None}
	assert body["content"] == {"ok": True, "detail": None}
	assert body["engine"] == {"available": False, "name": None}
	assert body["version"]


def test_reports_error_when_content_dir_is_missing(
	make_client: ClientFactory, tmp_path: Path
) -> None:
	response = make_client(content_dir=tmp_path / "missing").get("/api/health")

	assert response.status_code == 503
	body = response.json()
	assert body["status"] == "error"
	assert body["content"]["ok"] is False


def _find_engine() -> str | None:
	return shutil.which("stockfish") or shutil.which(DEFAULT_ENGINE_PATH)


@pytest.mark.skipif(_find_engine() is None, reason="Stockfish is not installed here")
def test_reports_ok_with_a_real_engine(make_client: ClientFactory) -> None:
	response = make_client(engine_path=_find_engine()).get("/api/health")

	body = response.json()
	assert response.status_code == 200
	assert body["status"] == "ok"
	assert body["engine"]["available"] is True
	assert body["engine"]["name"].startswith("Stockfish")
