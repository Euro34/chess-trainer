"""How an attempt maps to an FSRS rating, and the scheduler that applies it."""

from dataclasses import dataclass
from typing import Literal

from fsrs import Rating, Scheduler

type AttemptMode = Literal["learn", "practice", "mixed", "review", "play"]

# More mistakes than this in one attempt rate it Again.
MAX_MISTAKES_FOR_HARD = 2


@dataclass(frozen=True)
class AttemptOutcome:
	"""What happened in an attempt, as the trainer reports it."""

	mode: AttemptMode
	mistakes: int
	hints_used: int
	# The user gave up or asked to see a move.
	failed: bool


def rating_for(outcome: AttemptOutcome) -> Rating | None:
	"""The FSRS rating, or None for Learn, which does not affect scheduling.

	Failed or more than two mistakes: Again. One or two mistakes: Hard. No mistakes but a
	hint: Hard. Clean: Good. Easy is never given: finishing a line cleanly is the goal.
	"""
	if outcome.mode == "learn":
		return None
	if outcome.failed or outcome.mistakes > MAX_MISTAKES_FOR_HARD:
		return Rating.Again
	if outcome.mistakes > 0 or outcome.hints_used > 0:
		return Rating.Hard
	return Rating.Good


def create_scheduler(desired_retention: float) -> Scheduler:
	"""The FSRS scheduler with its default parameters and learning steps."""
	return Scheduler(desired_retention=desired_retention)
