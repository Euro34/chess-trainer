"""The openings service: course data and move judging, served from the content catalog."""

from collections import Counter
from collections.abc import Sequence

from app.chess_core.analysis import MoveAssessor
from app.chess_core.positions import board_after
from app.core.errors import AppError

from .content.catalog import Catalog
from .content.stats import count_by_source, count_origins, provenances, trap_provenances
from .content.validator import Course
from .game_lookup import CourseOpening, GameDescription, GameLookup
from .judging import LineChooser, MoveJudge
from .presenters import ContentPresenter
from .schemas import (
	CourseDetail,
	CourseListItem,
	CourseTextCounts,
	JudgeMoveRequest,
	JudgeMoveResponse,
	LineDetail,
	OpponentMoveResponse,
	Side,
	SourceOut,
	SourcesResponse,
	TrainingPosition,
)
from .verdicts import HTTP_NOT_FOUND

# How the sources page lists the texts of all traps together.
TRAPS_TITLE = "Traps in random openings"


class OpeningsService:
	"""Read-only access to courses, plus the move judge. Holds no per-user state."""

	def __init__(
		self,
		catalog: Catalog,
		analyzer: MoveAssessor | None,
		fallback_engine_name: str | None,
		playable_loss_cp: int,
		choose_line: LineChooser | None = None,
	) -> None:
		self._catalog = catalog
		self._present = ContentPresenter(catalog)

		def engine_name() -> str | None:
			# The analyzer learns the name when it first starts; the startup probe knows it too.
			return (analyzer.name if analyzer else None) or fallback_engine_name

		self._judge = MoveJudge(
			catalog, self._present, analyzer, engine_name, playable_loss_cp, choose_line
		)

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

	def describe_game(self, uci_moves: Sequence[str], side: Side) -> GameDescription:
		"""A played game's opening name and how it met our courses for `side`.

		Raises ValueError if a move is not legal.
		"""
		return GameLookup(self._catalog).describe(uci_moves, side)

	def course_openings(self) -> list[CourseOpening]:
		"""Each course with the opening name of the position where it starts."""
		return GameLookup(self._catalog).course_openings()

	def opening_fen(self, name: str) -> str | None:
		"""The FEN of the position this opening name first describes, or None if unknown."""
		moves = self._catalog.opening_names.first_moves(name)
		return board_after(moves).fen() if moves is not None else None

	def sources(self) -> SourcesResponse:
		"""The source registry with citation counts, and sourced/AI counts per course."""
		texts = {
			course.file.id: (course.file.name, list(provenances(course)))
			for course in sorted(self._catalog.courses.values(), key=lambda c: c.file.name)
		}
		if traps := self._catalog.traps.traps.values():
			texts["traps"] = (TRAPS_TITLE, [p for trap in traps for p in trap_provenances(trap)])
		citations: Counter[str] = Counter()
		counts: list[CourseTextCounts] = []
		for course_id, (name, found) in texts.items():
			citations.update(count_by_source(found))
			origins = count_origins(found)
			counts.append(
				CourseTextCounts(
					course_id=course_id,
					course_name=name,
					sourced=origins["sourced"],
					ai=origins["ai"],
				)
			)
		sources = [
			SourceOut(
				id=entry.id,
				name=entry.name,
				url=str(entry.url),
				license=entry.license,
				license_url=str(entry.license_url),
				checked_at=entry.checked_at,
				used_for=list(entry.used_for),
				sourced_text_count=citations[entry.id],
			)
			for entry in self._catalog.sources.values()
		]
		return SourcesResponse(
			sources=sources,
			courses=counts,
			total_sourced=sum(count.sourced for count in counts),
			total_ai=sum(count.ai for count in counts),
		)

	def _course(self, course_id: str) -> Course:
		course = self._catalog.courses.get(course_id)
		if course is None:
			raise AppError(HTTP_NOT_FOUND, "course_not_found", f"No course '{course_id}'.")
		return course
