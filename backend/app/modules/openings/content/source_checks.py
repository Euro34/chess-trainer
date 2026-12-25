"""Checks that moves and texts name real sources. Shared by courses and traps."""

import re
from collections.abc import Sequence

import chess

from app.chess_core.positions import side_to_move_at_ply

from .issues import IssueList
from .opening_names import OpeningNames
from .schema import (
	ExplainedText,
	MoveSource,
	Provenance,
	SourcedProvenance,
	SourceEntry,
	SourceUse,
)

WIKIBOOKS_ROOT = "Chess Opening Theory"
# One title segment: "3. Bc4" (White) or "3...Bc5" (Black), with optional annotations.
WIKIBOOKS_SEGMENT = re.compile(r"^\s*(\d+)\s*(\.\.\.|\.)\s*([^\s!?]+)[!?]*\s*$")
LICHESS_LOCATOR = re.compile(r"^[A-E][0-9]{2} .+$")
CHECK_MARKS = "+#"
# The only locator an engine move source may use: the move is the engine's best move.
ENGINE_LOCATOR = "best move"


def _strip_checks(san: str) -> str:
	return san.rstrip(CHECK_MARKS)


def moves_from_wikibooks_title(title: str) -> list[str] | None:
	"""Read the moves encoded in a Chess Opening Theory page title, or None if malformed."""
	root, *segments = title.split("/")
	if root != WIKIBOOKS_ROOT or not segments:
		return None
	moves: list[str] = []
	for ply, segment in enumerate(segments, start=1):
		match = WIKIBOOKS_SEGMENT.match(segment)
		if match is None:
			return None
		number, dots, san = int(match[1]), match[2], match[3]
		expected_dots = "." if ply % 2 == 1 else "..."
		if number != (ply + 1) // 2 or dots != expected_dots:
			return None
		moves.append(san)
	return moves


class SourceChecker:
	"""Checks sources against the registry and the opening-name data."""

	def __init__(
		self, registry: dict[str, SourceEntry], names: OpeningNames | None, issues: IssueList
	) -> None:
		self._registry = registry
		self._names = names
		self._issues = issues

	def move_sources(
		self,
		location: str,
		moves: Sequence[str],
		sources: Sequence[MoveSource],
		use: SourceUse,
		engine_color: chess.Color | None,
	) -> None:
		"""Every move needs a source. An engine move is allowed for `engine_color` only."""
		previous = 0
		for index, source in enumerate(sources):
			where = f"move_sources[{index}]"
			if source.up_to_ply <= previous:
				self._issues.error(location, f"{where}: up_to_ply must increase")
			if source.up_to_ply > len(moves):
				self._issues.error(location, f"{where}: up_to_ply is past the last move")
				continue
			if self._is_engine_source(source):
				self._check_engine_source(location, where, sources, index, previous, engine_color)
			else:
				covered = tuple(moves[: source.up_to_ply])
				self._check_locator(location, where, source, covered, use)
			previous = max(previous, source.up_to_ply)
		if previous != len(moves):
			self._issues.error(
				location,
				f"move_sources: the last source must cover the final move (ply {len(moves)}); "
				"if no source covers the rest, end the line earlier",
			)

	def _is_engine_source(self, source: MoveSource) -> bool:
		entry = self._registry.get(source.id)
		return entry is not None and entry.locator_format == "engine-best-move"

	def _check_engine_source(
		self,
		location: str,
		where: str,
		sources: Sequence[MoveSource],
		index: int,
		previous: int,
		color: chess.Color | None,
	) -> None:
		"""An engine choice may only add the trained side's final move to a sourced line."""
		source = sources[index]
		if source.locator != ENGINE_LOCATOR:
			self._issues.error(
				location, f"{where}: an engine source's locator must be '{ENGINE_LOCATOR}'"
			)
		if index == 0:
			self._issues.error(location, f"{where}: an engine move must follow a sourced line")
		if index != len(sources) - 1 or source.up_to_ply != previous + 1:
			self._issues.error(
				location, f"{where}: an engine source may cover only the line's final move"
			)
		if side_to_move_at_ply(source.up_to_ply) != color:
			self._issues.error(location, f"{where}: an engine move must be the trained side's move")

	def _check_locator(
		self,
		location: str,
		where: str,
		source: MoveSource,
		covered: tuple[str, ...],
		use: SourceUse,
	) -> None:
		entry = self._registry.get(source.id)
		if entry is None:
			self._issues.error(location, f"{where}: unknown source '{source.id}'")
			return
		if "moves" not in entry.used_for and use not in entry.used_for:
			self._issues.error(location, f"{where}: '{source.id}' is not a source for moves")
			return
		if entry.locator_format == "lichess-openings-name":
			self._check_lichess_locator(location, where, source.locator, covered)
		elif entry.locator_format == "wikibooks-page-title":
			self._check_wikibooks_locator(location, where, source.locator, covered)
		elif entry.locator_format == "explorer-line":
			if source.locator != " ".join(covered):
				self._issues.error(location, f"{where}: locator must be '{' '.join(covered)}'")
		else:
			self._issues.error(location, f"{where}: '{source.id}' has no locator format for moves")

	def _check_lichess_locator(
		self, location: str, where: str, locator: str, covered: tuple[str, ...]
	) -> None:
		if not LICHESS_LOCATOR.match(locator):
			self._issues.error(location, f"{where}: locator must be '<ECO> <exact name>'")
		elif self._names is None:
			self._issues.error(location, f"{where}: opening-name data is not available")
		elif not self._names.has_label(locator):
			self._issues.error(location, f"{where}: no opening named '{locator}'")
		elif not self._names.has_entry(locator, covered):
			self._issues.error(
				location,
				f"{where}: no '{locator}' entry starts with the first {len(covered)} moves",
			)

	def _check_wikibooks_locator(
		self, location: str, where: str, locator: str, covered: tuple[str, ...]
	) -> None:
		title_moves = moves_from_wikibooks_title(locator)
		if title_moves is None:
			self._issues.error(location, f"{where}: not a Chess Opening Theory page title")
			return
		# A deeper page also supports the moves leading to it, so the line may end earlier.
		title_start = [_strip_checks(m) for m in title_moves[: len(covered)]]
		if title_start != [_strip_checks(m) for m in covered]:
			self._issues.error(
				location,
				f"{where}: the page title does not start with the first {len(covered)} moves",
			)

	def text(self, location: str, field: str, text: ExplainedText) -> None:
		"""A text that names a source must name a real one, with a page of that source."""
		self.provenance(location, field, text.provenance)

	def provenance(self, location: str, field: str, provenance: Provenance) -> None:
		"""The same check for a provenance on its own."""
		if not isinstance(provenance, SourcedProvenance):
			return
		entry = self._registry.get(provenance.source_id)
		if entry is None:
			self._issues.error(location, f"{field}: unknown source '{provenance.source_id}'")
		elif "explanations" not in entry.used_for:
			self._issues.error(
				location, f"{field}: '{provenance.source_id}' is not a source for explanations"
			)
		elif not any(str(provenance.url).startswith(prefix) for prefix in entry.url_prefixes):
			self._issues.error(location, f"{field}: url is not a page of '{provenance.source_id}'")
