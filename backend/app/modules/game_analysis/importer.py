"""Import the latest N matching games of a player from a GameSource."""

import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Literal, cast

from .jobs import JobContext
from .models import GamePlayer
from .repository import GameRepository
from .source import GameSource, SkippedGame, SkipReason, SourceGame
from .summaries import ImportSummary

TimeClassFilter = Literal["all", "bullet", "blitz", "rapid", "daily"]
TIME_CLASS_FILTERS: frozenset[str] = frozenset({"all", "bullet", "blitz", "rapid", "daily"})


@dataclass(frozen=True)
class ImportRequest:
	"""What to import. `username` is already validated and lower-case."""

	username: str
	count: int
	time_class: TimeClassFilter
	rated_only: bool


def matches(game: SourceGame, request: ImportRequest) -> bool:
	"""The time-class and rated filters. An unknown rated status is not treated as casual."""
	if request.time_class != "all" and game.time_class != request.time_class:
		return False
	return not (request.rated_only and game.rated is False)


def run_import(
	source: GameSource,
	repository: GameRepository,
	request: ImportRequest,
	context: JobContext,
	clock: Callable[[], datetime],
) -> ImportSummary:
	"""Read archives newest first until `count` games match, then store them.

	Within an archive, games are sorted by end time (newest first) before filtering, so the
	result is the latest matching games whatever order the source lists them in.
	"""
	archive_ids = source.archive_ids(request.username)
	matched: list[SourceGame] = []
	skipped: Counter[SkipReason] = Counter()
	filtered_out = 0
	data_updated_at: datetime | None = None
	archives_read = 0
	for index, archive_id in enumerate(archive_ids):
		if context.cancelled() or len(matched) >= request.count:
			break
		context.report(index, len(archive_ids), f"Reading {archive_id} ({len(matched)} games)")
		archive = source.archive(request.username, archive_id)
		archives_read += 1
		if index == 0:
			data_updated_at = archive.last_modified
		for game in sorted(archive.games, key=_end_time_key, reverse=True):
			if len(matched) >= request.count:
				break
			if isinstance(game, SkippedGame):
				skipped[game.reason] += 1
			elif matches(game, request):
				matched.append(game)
			else:
				filtered_out += 1
	context.report(archives_read, len(archive_ids), f"Saving {len(matched)} games")
	rated_unknown = sum(1 for game in matched if game.rated is None)
	new = repository.add_games(request.username, matched)
	repository.save_player(
		GamePlayer(
			username=request.username,
			source=source.name,
			last_import_at=clock(),
			data_updated_at=data_updated_at,
			requested_count=request.count,
			time_class=request.time_class,
			rated_only=request.rated_only,
			found=len(matched),
			skipped_json=json.dumps(dict(skipped)),
			rated_unknown=rated_unknown,
		)
	)
	repository.commit()
	return ImportSummary(
		requested=request.count,
		found=len(matched),
		new=new,
		skipped=dict(skipped),
		filtered_out=filtered_out,
		rated_unknown=rated_unknown,
		archives_read=archives_read,
	)


def _end_time_key(game: SourceGame | SkippedGame) -> float:
	# Skipped games without an end time sort last; they are only counted.
	return game.end_time.timestamp() if game.end_time else float("-inf")


def as_filter(value: str) -> TimeClassFilter:
	"""A stored import filter (anything unknown reads as 'all')."""
	return cast(TimeClassFilter, value) if value in TIME_CLASS_FILTERS else "all"


def stored_time_class(value: TimeClassFilter) -> str | None:
	"""The time class an import filter selects in the database, or None for all."""
	return None if value == "all" else value
