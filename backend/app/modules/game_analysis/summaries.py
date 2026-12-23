"""What a finished job reports."""

from dataclasses import dataclass, field

from .source import SkipReason


@dataclass(frozen=True)
class ImportSummary:
	"""The outcome of an import: games matched, newly stored, and games left out."""

	requested: int
	found: int
	new: int
	skipped: dict[SkipReason, int] = field(default_factory=dict)
	# Games outside the chosen time class or casual games while rated-only was on.
	filtered_out: int = 0
	# Games kept although the source did not say whether they were rated.
	rated_unknown: int = 0
	archives_read: int = 0


@dataclass(frozen=True)
class AnalysisSummary:
	"""The outcome of an engine check."""

	games: int
	analysed: int
	positions_evaluated: int
	positions_from_cache: int
	# Games the engine could not finish (time limit hit before the node count).
	incomplete: int = 0


type JobResult = ImportSummary | AnalysisSummary
