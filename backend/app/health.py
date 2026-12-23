"""GET /api/health: is the app usable, and which optional parts are missing."""

import os
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from app.core.database import is_database_reachable
from app.modules.openings.content.catalog import CatalogLoad
from app.runtime import Runtime, get_runtime

router = APIRouter(tags=["health"])


class ComponentStatus(BaseModel):
	"""State of one dependency the app needs."""

	ok: bool
	detail: str | None = None


class EngineStatus(BaseModel):
	"""State of the optional chess engine."""

	available: bool
	name: str | None = None


class HealthResponse(BaseModel):
	"""'ok': everything works; 'degraded': the engine is missing; 'error': the app cannot work."""

	status: Literal["ok", "degraded", "error"]
	version: str
	database: ComponentStatus
	content: ComponentStatus
	engine: EngineStatus


def _count(number: int, noun: str) -> str:
	return f"{number} {noun}" if number == 1 else f"{number} {noun}s"


def _check_content(path: Path, content: CatalogLoad) -> ComponentStatus:
	if not path.is_dir():
		return ComponentStatus(ok=False, detail="Content directory not found.")
	if not os.access(path, os.R_OK | os.X_OK):
		return ComponentStatus(ok=False, detail="Content directory is not readable.")
	if content.errors:
		return ComponentStatus(
			ok=False,
			detail=f"{len(content.errors)} content errors; run `make validate-content`.",
		)
	catalog = content.catalog
	detail = f"{_count(len(catalog.courses), 'course')}, {_count(catalog.line_count, 'line')}"
	return ComponentStatus(ok=True, detail=detail)


def _check_database(runtime: Runtime) -> ComponentStatus:
	if is_database_reachable(runtime.db_engine):
		return ComponentStatus(ok=True)
	return ComponentStatus(ok=False, detail="Database is not reachable.")


@router.get(
	"/health",
	response_model=HealthResponse,
	responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": HealthResponse}},
)
def get_health(
	runtime: Annotated[Runtime, Depends(get_runtime)], response: Response
) -> HealthResponse:
	"""Report the state of the database, content directory and engine."""
	database = _check_database(runtime)
	content = _check_content(runtime.settings.content_dir, runtime.content)
	engine_info = runtime.engine_info
	engine = EngineStatus(
		available=engine_info is not None,
		name=engine_info.name if engine_info else None,
	)

	overall: Literal["ok", "degraded", "error"]
	if not (database.ok and content.ok):
		overall = "error"
		response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
	elif not engine.available:
		# The trainer still works without an engine; it just answers "unknown" more often.
		overall = "degraded"
	else:
		overall = "ok"

	return HealthResponse(
		status=overall,
		version=runtime.version,
		database=database,
		content=content,
		engine=engine,
	)
