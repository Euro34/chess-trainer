"""Counts of sourced and AI-written texts, for reports after each course."""

from collections import Counter
from collections.abc import Iterator

from app.modules.openings.content.schema import Provenance
from app.modules.openings.content.validator import Course


def _provenances(course: Course) -> Iterator[Provenance]:
	yield course.file.summary.provenance
	for line in course.lines.values():
		summary = line.file.summary
		yield summary.why_good.provenance
		yield summary.main_idea.provenance
		if summary.plans is not None:
			yield summary.plans.provenance
		yield from (note.provenance for note in line.file.notes)
		yield from (mistake.provenance for mistake in line.file.mistakes)


def count_origins(course: Course) -> Counter[str]:
	"""How many texts of the course are 'sourced' and how many 'ai'."""
	return Counter(provenance.origin for provenance in _provenances(course))
