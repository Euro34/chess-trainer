"""Counts of sourced and AI-written texts, for the sources page and content reports."""

from collections import Counter
from collections.abc import Iterable, Iterator

from .schema import Provenance
from .traps import Trap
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
			yield quiz.advantages.why.provenance
			yield quiz.plan.why.provenance
		yield from (note.provenance for note in line.file.notes)
		yield from (mistake.provenance for mistake in line.file.mistakes)


def trap_provenances(trap: Trap) -> Iterator[Provenance]:
	"""The provenance of every text of a trap."""
	yield trap.file.idea.provenance
	yield trap.file.answer.provenance
	yield from (mistake.provenance for mistake in trap.file.mistakes)


def count_origins(texts: Iterable[Provenance]) -> Counter[str]:
	"""How many texts are 'sourced' and how many 'ai'."""
	return Counter(provenance.origin for provenance in texts)


def count_by_source(texts: Iterable[Provenance]) -> Counter[str]:
	"""How many sourced texts cite each source id."""
	return Counter(provenance.source_id for provenance in texts if provenance.origin == "sourced")
