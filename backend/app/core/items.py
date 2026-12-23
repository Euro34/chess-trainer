"""Trainable items, as the shared progress system sees them.

Progress refers to content by `item_type` + `item_id` only (e.g. `opening_line` and
`italian-game-white/giuoco-pianissimo`). Each training module describes its own items through
an `ItemCatalog`, so progress never imports a module's internals and new item types (tactics,
endgames) need no change to the progress code.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ItemInfo:
	"""What the progress pages show about an item."""

	item_type: str
	item_id: str
	title: str
	# The item's group, e.g. the course of an opening line.
	group_id: str
	group_title: str


class ItemCatalog(Protocol):
	"""Describes the items of one type."""

	@property
	def item_type(self) -> str:
		"""The `item_type` this catalog answers for."""
		...

	def describe(self, item_id: str) -> ItemInfo | None:
		"""The item, or None if the content no longer has it."""
		...


class ItemRegistry:
	"""All item catalogs, looked up by item type."""

	def __init__(self, catalogs: Iterable[ItemCatalog]) -> None:
		self._catalogs = {catalog.item_type: catalog for catalog in catalogs}

	def describe(self, item_type: str, item_id: str) -> ItemInfo | None:
		"""The item, or None for an unknown type or an item missing from the content."""
		catalog = self._catalogs.get(item_type)
		return catalog.describe(item_id) if catalog else None
