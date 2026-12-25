"""Opening names from the CC0 lichess-org/chess-openings TSV files stored in the content folder."""

import csv
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from app.chess_core.positions import MoveSequenceError, PlayedMove, replay

from .issues import ContentIssue

TSV_COLUMNS = ("eco", "name", "pgn")
MOVE_NUMBER = re.compile(r"^\d+\.+$")


@dataclass(frozen=True)
class NamedOpening:
	"""One TSV row: a named position and a move sequence that reaches it."""

	eco: str
	name: str
	moves: tuple[str, ...]

	@property
	def label(self) -> str:
		"""ECO code and name, the form used in move_sources locators."""
		return f"{self.eco} {self.name}"


def opening_family(name: str) -> str:
	"""'Sicilian Defense: Alapin Variation' -> 'Sicilian Defense'."""
	return name.split(":")[0]


def belongs_to(name: str, opening: str) -> bool:
	"""Whether a name is this opening or one of its variations."""
	return name == opening or name.startswith((f"{opening}:", f"{opening},"))


def pgn_to_moves(pgn: str) -> tuple[str, ...]:
	"""'1. e4 e5 2. Nf3' -> ('e4', 'e5', 'Nf3')."""
	return tuple(token for token in pgn.split() if not MOVE_NUMBER.match(token))


class OpeningNames:
	"""Lookup by position (for naming any position) and by label (for checking locators)."""

	def __init__(self, entries: list[tuple[NamedOpening, list[PlayedMove]]]) -> None:
		self._by_key: dict[str, list[NamedOpening]] = {}
		self._by_label: dict[str, list[NamedOpening]] = {}
		# The shortest move sequence for each name: the position the name first describes.
		self._first_by_name: dict[str, NamedOpening] = {}
		# For every position on the way: the next move of each row, and the families it leads to.
		self._next_moves: dict[str, list[str]] = {}
		self._families: dict[str, set[str]] = {}
		# For every position on the way: the shortest row that passes through it.
		self._through: dict[str, NamedOpening] = {}
		self._lines = [
			(opening.name, tuple(move.move.uci() for move in played)) for opening, played in entries
		]
		self.max_plies = max((len(opening.moves) for opening, _ in entries), default=0)
		for opening, played in entries:
			key = played[-1].key_after
			family = opening_family(opening.name)
			for move in played:
				self._next_moves.setdefault(move.key_before, []).append(move.move.uci())
				self._families.setdefault(move.key_after, set()).add(family)
				known = self._through.get(move.key_after)
				if known is None or len(opening.moves) < len(known.moves):
					self._through[move.key_after] = opening
			self._by_key.setdefault(key, []).append(opening)
			self._by_label.setdefault(opening.label, []).append(opening)
			first = self._first_by_name.get(opening.name)
			if first is None or len(opening.moves) < len(first.moves):
				self._first_by_name[opening.name] = opening

	def __len__(self) -> int:
		return sum(len(openings) for openings in self._by_label.values())

	def lines(self) -> Iterator[tuple[str, tuple[str, ...]]]:
		"""Every row's name with its moves in UCI."""
		return iter(self._lines)

	def named_at(self, key: str) -> list[NamedOpening]:
		"""Every name given to this exact position."""
		return self._by_key.get(key, [])

	def through(self, key: str) -> NamedOpening | None:
		"""The shortest listed opening that passes through or ends in this position."""
		return self._through.get(key)

	def search(self, text: str, limit: int) -> list[str]:
		"""Names containing every word of `text`, the most general (shortest) first."""
		words = text.casefold().split()
		found = [name for name in self._first_by_name if all(w in name.casefold() for w in words)]
		return sorted(found, key=lambda name: (len(name), name))[:limit]

	def is_name(self, name: str) -> bool:
		"""Whether a row has exactly this name."""
		return name in self._first_by_name

	def next_moves(self, key: str) -> list[str]:
		"""The UCI moves that listed openings play from this position, one entry per row."""
		return self._next_moves.get(key, [])

	def is_specific_family(self, family: str) -> bool:
		"""False for a family that other openings branch from, such as "Queen's Pawn Game".

		Sharing such a name says little about whether two openings are related.
		"""
		first = self._first_by_name.get(family)
		if first is None:
			return False
		return self._families.get(replay(first.moves)[-1].key_after) == {family}

	def first_moves(self, name: str) -> tuple[str, ...] | None:
		"""The shortest listed moves for a row with exactly this name, or None."""
		opening = self._first_by_name.get(name)
		return opening.moves if opening else None

	def has_entry(self, label: str, moves: tuple[str, ...]) -> bool:
		"""True if a row with this label starts with these moves (it may continue further)."""
		return any(
			opening.moves[: len(moves)] == moves for opening in self._by_label.get(label, [])
		)

	def has_label(self, label: str) -> bool:
		"""True if any row has this ECO code and name."""
		return label in self._by_label


def load_opening_names(directory: Path) -> tuple[OpeningNames, list[ContentIssue]]:
	"""Read every *.tsv file in `directory`. Rows whose moves are illegal become errors."""
	issues: list[ContentIssue] = []
	entries: list[tuple[NamedOpening, list[PlayedMove]]] = []
	files = sorted(directory.glob("*.tsv"))
	if not files:
		issues.append(ContentIssue("error", str(directory), "no opening-name TSV files found"))
	for path in files:
		with path.open(newline="", encoding="utf-8") as file:
			reader = csv.DictReader(file, delimiter="\t")
			if tuple(reader.fieldnames or ()) != TSV_COLUMNS:
				issues.append(ContentIssue("error", str(path), f"expected columns {TSV_COLUMNS}"))
				continue
			for row_number, row in enumerate(reader, start=2):
				opening = NamedOpening(row["eco"], row["name"], pgn_to_moves(row["pgn"]))
				try:
					played = replay(opening.moves)
				except MoveSequenceError as error:
					issues.append(ContentIssue("error", f"{path}:{row_number}", str(error)))
					continue
				entries.append((opening, played))
	return OpeningNames(entries), issues
