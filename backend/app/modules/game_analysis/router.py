"""HTTP routes of My Games."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.errors import ErrorResponse
from app.modules.openings.router import get_openings_service
from app.modules.openings.service import OpeningsService
from app.runtime import Runtime, get_runtime, get_session

from .repository import GameRepository
from .schemas import (
	CurrentJob,
	DeleteResult,
	ImportIn,
	JobOut,
	OpeningDetailOut,
	PlayerOut,
	ReportOut,
)
from .service import MyGamesService
from .source import Color, TimeClass

router = APIRouter(prefix="/my-games", tags=["my-games"])

NOT_IMPORTED: dict[int | str, dict[str, object]] = {
	404: {"model": ErrorResponse, "description": "No games imported for this name."}
}
BUSY: dict[int | str, dict[str, object]] = {
	409: {"model": ErrorResponse, "description": "Another job is running."}
}
JOB_NOT_FOUND: dict[int | str, dict[str, object]] = {
	404: {"model": ErrorResponse, "description": "No such job."}
}


def get_my_games_service(
	runtime: Annotated[Runtime, Depends(get_runtime)],
	session: Annotated[Session, Depends(get_session)],
	openings: Annotated[OpeningsService, Depends(get_openings_service)],
) -> MyGamesService:
	"""A service bound to this request's session."""
	return MyGamesService(
		GameRepository(session), runtime.my_games, openings, runtime.sessions, runtime.settings
	)


Service = Annotated[MyGamesService, Depends(get_my_games_service)]
TimeClassQuery = Annotated[TimeClass | None, Query(description="Only games of this time class.")]


@router.get("/players")
def players(service: Service) -> list[PlayerOut]:
	"""Every username with imported games."""
	return service.players()


@router.post("/imports", status_code=202, responses=BUSY)
def start_import(request: ImportIn, service: Service) -> JobOut:
	"""Start importing from Chess.com in the background. Poll the returned job."""
	return service.start_import(request)


@router.post(
	"/players/{username}/analysis",
	status_code=202,
	responses={
		**NOT_IMPORTED,
		**BUSY,
		503: {"model": ErrorResponse, "description": "No chess engine is available."},
	},
)
def start_analysis(username: str, service: Service) -> JobOut:
	"""Start the engine check of the player's imported games in the background."""
	return service.start_analysis(username)


@router.get("/jobs/current")
def current_job(service: Service) -> CurrentJob:
	"""The running job, or the last finished one."""
	return service.current_job()


@router.get("/jobs/{job_id}", responses=JOB_NOT_FOUND)
def job(job_id: int, service: Service) -> JobOut:
	"""One job's progress and result."""
	return service.job(job_id)


@router.post("/jobs/{job_id}/cancel", responses=JOB_NOT_FOUND)
def cancel_job(job_id: int, service: Service) -> JobOut:
	"""Ask a running job to stop after its current step."""
	return service.cancel_job(job_id)


@router.get("/players/{username}/report", responses=NOT_IMPORTED)
def report(username: str, service: Service, time_class: TimeClassQuery = None) -> ReportOut:
	"""Results by colour and opening, engine coverage and what to train next."""
	return service.report(username, time_class)


@router.get(
	"/players/{username}/opening",
	responses={404: {"model": ErrorResponse, "description": "No games with this opening."}},
)
def opening(
	username: str,
	color: Color,
	family: Annotated[str, Query(min_length=1, max_length=200)],
	service: Service,
	variation: Annotated[
		str | None,
		Query(
			max_length=200,
			description="Leave out for the whole family; empty for games named by family only.",
		),
	] = None,
	time_class: TimeClassQuery = None,
) -> OpeningDetailOut:
	"""One opening for one colour: results, engine findings, course deviations and games."""
	return service.opening(username, color, family, variation, time_class)


@router.delete("/players/{username}", responses=BUSY)
def delete_player(username: str, service: Service) -> DeleteResult:
	"""Delete every imported game and engine result of this username."""
	return service.delete_player(username)
