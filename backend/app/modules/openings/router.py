"""HTTP routes of the openings module."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.errors import ErrorResponse
from app.runtime import Runtime, get_runtime

from .schemas import (
	CourseDetail,
	CourseListItem,
	JudgeMoveRequest,
	JudgeMoveResponse,
	LineDetail,
	OpponentMoveResponse,
	SourcesResponse,
	TrainingPosition,
)
from .service import OpeningsService

NOT_FOUND: dict[int | str, dict[str, object]] = {
	404: {"model": ErrorResponse, "description": "Unknown course or line."}
}
TRAINING_ERRORS: dict[int | str, dict[str, object]] = {
	**NOT_FOUND,
	409: {
		"model": ErrorResponse,
		"description": "The moves do not fit the line (wrong turn, finished, or off the line).",
	},
}

router = APIRouter(prefix="/openings", tags=["openings"])
# The source registry belongs to the content, which today is opening content only.
sources_router = APIRouter(prefix="/sources", tags=["sources"])


def get_openings_service(runtime: Annotated[Runtime, Depends(get_runtime)]) -> OpeningsService:
	"""Build the service from the shared runtime (cheap: it only wraps shared objects)."""
	return OpeningsService(
		runtime.content.catalog,
		runtime.analyzer,
		runtime.engine_info.name if runtime.engine_info else None,
		runtime.settings.judge_playable_loss_cp,
	)


Service = Annotated[OpeningsService, Depends(get_openings_service)]


@router.get("/courses")
def list_courses(service: Service) -> list[CourseListItem]:
	"""All courses."""
	return service.list_courses()


@router.get("/courses/{course_id}", responses=NOT_FOUND)
def get_course(course_id: str, service: Service) -> CourseDetail:
	"""One course with its lines."""
	return service.course(course_id)


@router.get("/courses/{course_id}/lines/{line_id}", responses=NOT_FOUND)
def get_line(course_id: str, line_id: str, service: Service) -> LineDetail:
	"""One line: moves, notes and the end-of-line explanation."""
	return service.line(course_id, line_id)


# Plain `def` (not async): judging may wait for the engine, so FastAPI runs it in a thread.
@router.post("/judge-move", responses=TRAINING_ERRORS)
def judge_move(request: JudgeMoveRequest, service: Service) -> JudgeMoveResponse:
	"""Judge the trained side's move. Stateless: the request carries every move played."""
	return service.judge(request)


@router.post("/opponent-move", responses=TRAINING_ERRORS)
def opponent_move(request: TrainingPosition, service: Service) -> OpponentMoveResponse:
	"""The opponent's next move, e.g. White's first move when the trained side is Black."""
	return service.opponent_move(request)


@sources_router.get("")
def list_sources(service: Service) -> SourcesResponse:
	"""Sources, their licences, and how many texts are sourced or AI-written."""
	return service.sources()
