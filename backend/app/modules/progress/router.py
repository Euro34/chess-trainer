"""HTTP routes of the progress system."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.errors import ErrorResponse
from app.runtime import Runtime, get_rating_book, get_runtime, get_session

from .ratings import SqlRatingBook
from .repository import ProgressRepository
from .schemas import AttemptIn, AttemptResult, ProgressSummary, RatingOut, ResetResult, ReviewQueue
from .service import ProgressService

router = APIRouter(prefix="/progress", tags=["progress"])


def get_progress_service(
	runtime: Annotated[Runtime, Depends(get_runtime)],
	session: Annotated[Session, Depends(get_session)],
	clock: Annotated[Clock, Depends(get_clock)],
) -> Iterator[ProgressService]:
	"""A service bound to this request's database session."""
	yield ProgressService(ProgressRepository(session), runtime.items, runtime.scheduler, clock)


Service = Annotated[ProgressService, Depends(get_progress_service)]


@router.post(
	"/attempts",
	responses={404: {"model": ErrorResponse, "description": "The item is not in the content."}},
)
def record_attempt(attempt: AttemptIn, service: Service) -> AttemptResult:
	"""Store a finished attempt. Unless it was Learn, the item's review is rescheduled."""
	return service.record_attempt(attempt)


@router.get("/summary")
def summary(service: Service) -> ProgressSummary:
	"""Progress of every item that has any, plus the latest attempts."""
	return service.summary()


@router.get("/review-queue")
def review_queue(service: Service) -> ReviewQueue:
	"""Items due for review now."""
	return service.review_queue()


@router.get("/ratings")
def ratings(book: Annotated[SqlRatingBook, Depends(get_rating_book)]) -> list[RatingOut]:
	"""Every rating with its latest games."""
	return book.ratings()


@router.delete("")
def reset(service: Service) -> ResetResult:
	"""Delete all attempts, reviews and ratings. The app asks for confirmation first."""
	return service.reset()
