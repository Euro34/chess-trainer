"""Turning validated content into API models."""

import chess

from .content.catalog import Catalog
from .content.schema import ExplainedText, Provenance, SourcedProvenance
from .content.traps import Trap
from .content.validator import Course, Line
from .game_lookup import entry_fen
from .play_schemas import TrapInfo
from .schemas import (
	AiProvenanceOut,
	CourseDetail,
	CourseListItem,
	LineDetail,
	LineListItem,
	LineSummaryOut,
	MoveOut,
	MoveSourceOut,
	NoteOut,
	ProvenanceOut,
	SourcedProvenanceOut,
	TextOut,
)


class ContentPresenter:
	"""Converts content models to response models, adding source names from the registry."""

	def __init__(self, catalog: Catalog) -> None:
		self._catalog = catalog

	def provenance(self, provenance: Provenance) -> ProvenanceOut:
		"""Provenance with the source's display name."""
		if not isinstance(provenance, SourcedProvenance):
			return AiProvenanceOut(origin="ai")
		return SourcedProvenanceOut(
			origin="sourced",
			source_id=provenance.source_id,
			source_name=self._source_name(provenance.source_id),
			url=str(provenance.url),
			retrieved_at=provenance.retrieved_at,
		)

	def text(self, text: ExplainedText) -> TextOut:
		"""A text with its provenance."""
		return TextOut(text=text.text, provenance=self.provenance(text.provenance))

	def note(self, line: Line, ply: int) -> NoteOut | None:
		"""The line's note for the move at `ply`, if it has one."""
		for note in line.file.notes:
			if note.ply == ply:
				return NoteOut(ply=ply, text=note.text, provenance=self.provenance(note.provenance))
		return None

	def trap(self, trap: Trap, board: chess.Board) -> TrapInfo:
		"""A trap that has just been set on this board."""
		file = trap.file
		answer = board.parse_san(file.answer.move)
		return TrapInfo(
			name=file.name,
			idea=self.text(file.idea),
			answer_move=MoveOut(uci=answer.uci(), san=board.san(answer)),
			answer=self.text(file.answer),
			fall_share=file.fall_share,
			players=file.popularity.players,
			games=file.popularity.games,
			source_url=str(file.popularity.url),
			retrieved_at=file.popularity.retrieved_at,
		)

	def course_item(self, course: Course) -> CourseListItem:
		"""A course as listed."""
		file = course.file
		return CourseListItem(
			id=file.id,
			name=file.name,
			side=file.side,
			eco_codes=list(file.eco_codes),
			main_line_id=file.main_line_id,
			line_count=len(course.lines),
		)

	def course_detail(self, course: Course) -> CourseDetail:
		"""A course with its lines in line_order."""
		return CourseDetail(
			**self.course_item(course).model_dump(),
			summary=self.text(course.file.summary),
			start_fen=entry_fen(course),
			lines=[self.line_item(line) for line in course.lines.values()],
		)

	def line_item(self, line: Line) -> LineListItem:
		"""A line as listed in its course."""
		file = line.file
		return LineListItem(
			id=file.id,
			name=file.name,
			kind=file.kind,
			parent_line_id=file.parent_line_id,
			branch_ply=line.branch_ply,
			branch_move=self._branch_move(line),
			move_count=len(line.played),
		)

	def line_detail(self, course: Course, line: Line) -> LineDetail:
		"""Everything the trainer needs to show a line."""
		file = line.file
		summary = file.summary
		return LineDetail(
			**self.line_item(line).model_dump(),
			course_id=course.file.id,
			side=course.file.side,
			moves=[MoveOut(uci=move.move.uci(), san=move.canonical_san) for move in line.played],
			notes=[
				NoteOut(ply=note.ply, text=note.text, provenance=self.provenance(note.provenance))
				for note in sorted(file.notes, key=lambda note: note.ply)
			],
			summary=LineSummaryOut(
				why_good=self.text(summary.why_good),
				main_idea=self.text(summary.main_idea),
				plans=self.text(summary.plans) if summary.plans else None,
			),
			move_sources=[
				MoveSourceOut(
					source_id=source.id,
					source_name=self._source_name(source.id),
					locator=source.locator,
					up_to_ply=source.up_to_ply,
					engine_choice=self._is_engine_source(source.id),
				)
				for source in file.move_sources
			],
		)

	@staticmethod
	def _branch_move(line: Line) -> MoveOut | None:
		if line.branch_ply is None:
			return None
		played = line.played[line.branch_ply - 1]
		return MoveOut(uci=played.move.uci(), san=played.canonical_san)

	def _is_engine_source(self, source_id: str) -> bool:
		source = self._catalog.sources.get(source_id)
		return source is not None and source.locator_format == "engine-best-move"

	def _source_name(self, source_id: str) -> str:
		source = self._catalog.sources.get(source_id)
		# The validator guarantees registered sources; the fallback only guards display.
		return source.name if source else source_id
