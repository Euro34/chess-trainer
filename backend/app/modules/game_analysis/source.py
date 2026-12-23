"""The interface every game importer implements, and the source-neutral game it produces."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol, cast

Color = Literal["white", "black"]
GameResult = Literal["win", "draw", "loss"]
TimeClass = Literal["bullet", "blitz", "rapid", "daily", "unknown"]
TIME_CLASSES: frozenset[str] = frozenset({"bullet", "blitz", "rapid", "daily"})
RESULTS: frozenset[str] = frozenset({"win", "draw", "loss"})
SkipReason = Literal[
	"variant",
	"custom_start",
	"no_moves",
	"unreadable",
	"player_not_in_game",
	"result_mismatch",
	"missing_fields",
]


def as_time_class(value: str) -> TimeClass:
	"""A stored time class, or 'unknown' for anything else."""
	return cast(TimeClass, value) if value in TIME_CLASSES else "unknown"


def as_result(value: str) -> GameResult:
	"""A stored result; the database only ever holds the three known values."""
	if value not in RESULTS:
		raise ValueError(f"Unknown result {value!r}")
	return cast(GameResult, value)


@dataclass(frozen=True)
class SourceGame:
	"""One finished standard game from the starting position, seen from my side."""

	url: str
	end_time: datetime
	my_color: Color
	my_rating: int | None
	opponent: str
	opponent_rating: int | None
	result: GameResult
	# How the game ended for me, in the source's own words (e.g. "resigned", "agreed").
	termination: str
	time_class: TimeClass
	time_control: str
	# None when the source does not say whether the game was rated.
	rated: bool | None
	moves_uci: tuple[str, ...]


@dataclass(frozen=True)
class SkippedGame:
	"""A game the importer cannot use, and why."""

	reason: SkipReason
	end_time: datetime | None


@dataclass(frozen=True)
class Archive:
	"""One batch of games (Chess.com: a month) and when the source last changed it."""

	games: Sequence[SourceGame | SkippedGame]
	last_modified: datetime | None


class SourceError(Exception):
	"""The source refused or failed a request; `code` becomes the API error code."""

	def __init__(self, status_code: int, code: str, message: str) -> None:
		super().__init__(message)
		self.status_code = status_code
		self.code = code
		self.message = message


class GameSource(Protocol):
	"""A site that publishes a player's games in batches. Chess.com today."""

	@property
	def name(self) -> str:
		"""Short display name, e.g. 'Chess.com'."""
		...

	def archive_ids(self, username: str) -> list[str]:
		"""The player's archives, newest first."""
		...

	def archive(self, username: str, archive_id: str) -> Archive:
		"""Every game of one archive, parsed or skipped."""
		...
