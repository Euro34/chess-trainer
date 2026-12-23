"""Opening lines as progress items: `opening_line` with id `<course_id>/<line_id>`."""

from app.core.items import ItemInfo

from .content.catalog import Catalog

OPENING_LINE = "opening_line"
ID_SEPARATOR = "/"


def opening_line_id(course_id: str, line_id: str) -> str:
	"""The progress item id of a line."""
	return f"{course_id}{ID_SEPARATOR}{line_id}"


class OpeningLineItems:
	"""Describes opening lines for the progress system."""

	item_type = OPENING_LINE

	def __init__(self, catalog: Catalog) -> None:
		self._catalog = catalog

	def describe(self, item_id: str) -> ItemInfo | None:
		"""The line and its course, or None if either is gone."""
		course_id, _, line_id = item_id.partition(ID_SEPARATOR)
		course = self._catalog.courses.get(course_id)
		line = course.lines.get(line_id) if course else None
		if course is None or line is None:
			return None
		return ItemInfo(OPENING_LINE, item_id, line.file.name, course_id, course.file.name)
