"""Reading Wikibooks "Chess Opening Theory" pages by move sequence, for authoring content."""

import urllib.parse
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from app.modules.openings.content.source_checks import WIKIBOOKS_ROOT

from .http import HttpClient, JsonCache

API_URL = "https://en.wikibooks.org/w/api.php"
SITE = "https://en.wikibooks.org"
MAX_LIST = 500


@dataclass(frozen=True)
class WikibooksPage:
	"""One revision of a page, with a permanent link to exactly that revision."""

	title: str
	revision_id: int
	revision_time: str
	retrieved_at: str
	wikitext: str

	@property
	def permalink(self) -> str:
		"""URL of this exact revision, the form stored in `provenance.url`."""
		query = urllib.parse.urlencode(
			{"title": self.title.replace(" ", "_"), "oldid": self.revision_id}
		)
		return f"{SITE}/w/index.php?{query}"


def title_for_moves(moves: Sequence[str]) -> str:
	"""The page title for a move sequence, e.g. 'Chess Opening Theory/1. e4/1...e5'."""
	segments = [WIKIBOOKS_ROOT]
	for ply, san in enumerate(moves, start=1):
		number = (ply + 1) // 2
		bare = san.rstrip("+#")
		segments.append(f"{number}. {bare}" if ply % 2 == 1 else f"{number}...{bare}")
	return "/".join(segments)


class WikibooksClient:
	"""Fetches pages through the MediaWiki API, caching each title's latest revision."""

	def __init__(self, http: HttpClient, cache: JsonCache) -> None:
		self._http = http
		self._cache = cache

	def page(self, title: str, refresh: bool = False) -> WikibooksPage | None:
		"""The latest revision of `title`, or None if the page does not exist."""
		key = f"wikibooks-page:{title}"
		cached = None if refresh else self._cache.get(key)
		if cached is None:
			cached = self._fetch_page(title)
			self._cache.put(key, cached)
		if cached.get("missing"):
			return None
		return WikibooksPage(**cached)

	def child_moves(self, title: str) -> list[str]:
		"""Titles of pages one move deeper than `title`."""
		params = {
			"action": "query",
			"list": "allpages",
			"apprefix": f"{title}/",
			"aplimit": str(MAX_LIST),
			"format": "json",
			"formatversion": "2",
		}
		data = self._http.get_json(f"{API_URL}?{urllib.parse.urlencode(params)}")
		depth = title.count("/") + 1
		return [
			page["title"] for page in data["query"]["allpages"] if page["title"].count("/") == depth
		]

	def _fetch_page(self, title: str) -> dict[str, Any]:
		params = {
			"action": "query",
			"prop": "revisions",
			"rvprop": "ids|timestamp|content",
			"rvslots": "main",
			"titles": title,
			"format": "json",
			"formatversion": "2",
		}
		data = self._http.get_json(f"{API_URL}?{urllib.parse.urlencode(params)}")
		page = data["query"]["pages"][0]
		if page.get("missing"):
			return {"missing": True}
		revision = page["revisions"][0]
		return {
			"title": page["title"],
			"revision_id": revision["revid"],
			"revision_time": revision["timestamp"],
			"retrieved_at": datetime.now(UTC).date().isoformat(),
			"wikitext": revision["slots"]["main"]["content"],
		}
