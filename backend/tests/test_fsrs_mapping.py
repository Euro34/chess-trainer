"""How attempts map to FSRS ratings (docs/ARCHITECTURE.md, "Progress and review")."""

import pytest
from fsrs import Rating

from app.modules.progress.scheduling import AttemptMode, AttemptOutcome, rating_for


def outcome(
	mistakes: int = 0, hints: int = 0, failed: bool = False, mode: AttemptMode = "practice"
) -> AttemptOutcome:
	return AttemptOutcome(mode=mode, mistakes=mistakes, hints_used=hints, failed=failed)


@pytest.mark.parametrize(
	("attempt", "expected"),
	[
		(outcome(), Rating.Good),
		(outcome(hints=1), Rating.Hard),
		(outcome(mistakes=1), Rating.Hard),
		(outcome(mistakes=2), Rating.Hard),
		(outcome(mistakes=2, hints=3), Rating.Hard),
		(outcome(mistakes=3), Rating.Again),
		(outcome(failed=True), Rating.Again),
		(outcome(failed=True, mistakes=0, hints=1), Rating.Again),
	],
	ids=[
		"clean",
		"hint only",
		"one mistake",
		"two mistakes",
		"two mistakes and hints",
		"three mistakes",
		"failed",
		"failed beats hints",
	],
)
def test_rating_table(attempt: AttemptOutcome, expected: Rating) -> None:
	assert rating_for(attempt) == expected


@pytest.mark.parametrize("mode", ["practice", "mixed", "review", "play"])
def test_every_mode_but_learn_is_rated(mode: AttemptMode) -> None:
	assert rating_for(outcome(mode=mode)) == Rating.Good


def test_learn_is_never_rated() -> None:
	assert rating_for(outcome(mode="learn", failed=True, mistakes=5)) is None


def test_easy_is_never_given() -> None:
	attempts = [outcome(mistakes=m, hints=h) for m in range(4) for h in range(3)]
	assert Rating.Easy not in {rating_for(attempt) for attempt in attempts}
