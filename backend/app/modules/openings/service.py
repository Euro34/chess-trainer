"""The openings service: course data and move judging, served from the content catalog."""

from app.chess_core.analysis import MoveAssessor
from app.core.errors import AppError

from .content.catalog import Catalog
from .content.validator import Course
from .judging import HTTP_NOT_FOUND, MoveJudge
from .presenters import ContentPresenter
from .schemas import (
	CourseDetail,
	CourseListItem,
	JudgeMoveRequest,
	JudgeMoveResponse,
	LineDetail,
	OpponentMoveResponse,
	TrainingPosition,
)


class OpeningsService:
	"""Read-only access to courses, plus the move judge. Holds no per-user state."""

	def __init__(
		self,
		catalog: Catalog,
		analyzer: MoveAssessor | None,
		fallback_engine_name: str | None,
		playable_loss_cp: int,
	) -> None:
		self._catalog = catalog
		self._present = ContentPresenter(catalog)

		def engine_name() -> str | None:
			# The analyzer learns the name when it first starts; the startup probe knows it too.
			return (analyzer.name if analyzer else None) or fallback_engine_name

		self._judge = MoveJudge(catalog, self._present, analyzer, engine_name, playable_loss_cp)

	def list_courses(self) -> list[CourseListItem]:
		"""Every valid course, in a stable order."""
		courses = sorted(self._catalog.courses.values(), key=lambda course: course.file.name)
		return [self._present.course_item(course) for course in courses]

	def course(self, course_id: str) -> CourseDetail:
		"""One course with its lines."""
		return self._present.course_detail(self._course(course_id))

	def line(self, course_id: str, line_id: str) -> LineDetail:
		"""One line with its moves, notes and summary."""
		course = self._course(course_id)
		line = course.lines.get(line_id)
		if line is None:
			raise AppError(HTTP_NOT_FOUND, "line_not_found", f"Course has no line '{line_id}'.")
		return self._present.line_detail(course, line)

	def judge(self, request: JudgeMoveRequest) -> JudgeMoveResponse:
		"""Judge the trained side's move."""
		return self._judge.judge(request)

	def opponent_move(self, request: TrainingPosition) -> OpponentMoveResponse:
		"""The opponent's next move in the line."""
		return self._judge.opponent_move(request)

	def _course(self, course_id: str) -> Course:
		course = self._catalog.courses.get(course_id)
		if course is None:
			raise AppError(HTTP_NOT_FOUND, "course_not_found", f"No course '{course_id}'.")
		return course
