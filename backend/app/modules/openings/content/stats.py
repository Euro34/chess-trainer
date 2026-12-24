"""Counts of sourced and AI-written texts, for the sources page and content reports."""

from collections import Counter
from collections.abc import Iterator

from .schema import Provenance
from .validator import Course


def provenances(course: Course) -> Iterator[Provenance]:
	"""Every explanation's provenance: course summary, line summaries, quizzes, notes, mistakes."""
	yield course.file.summary.provenance
	for line in course.lines.values():
		summary = line.file.summary
		yield summary.why_good.provenance
		yield summary.main_idea.provenance
		if summary.plans is not None:
			yield summary.plans.provenance
		quiz = line.file.quiz
		if quiz is not None:
			yield quiz.factors.why.provenance
			yield quiz.plan.why.provenance
		yield from (note.provenance for note in line.file.notes)
		yield from (mistake.provenance for mistake in line.file.mistakes)


def count_origins(course: Course) -> Counter[str]:
	"""How many texts of the course are 'sourced' and how many 'ai'."""
	return Counter(provenance.origin for provenance in provenances(course))


def count_by_source(course: Course) -> Counter[str]:
	"""How many sourced texts of the course cite each source id."""
	return Counter(
		provenance.source_id for provenance in provenances(course) if provenance.origin == "sourced"
	)
