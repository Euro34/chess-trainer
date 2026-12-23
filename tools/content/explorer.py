"""Lichess Opening Explorer (optional): move popularity for choosing realistic side lines.

The token comes only from the LICHESS_TOKEN environment variable. It is sent in a header,
never in a URL, and never printed, logged or stored. Popularity numbers are for the author's
choice of lines only; they are never written into content.
"""

import os
import urllib.parse
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from .http import HttpClient, JsonCache

EXPLORER_URL = "https://explorer.lichess.ovh"
TOKEN_VARIABLE = "LICHESS_TOKEN"
# Player games filtered to serious time controls and stronger players.
PLAYER_FILTERS = {"speeds": "blitz,rapid,classical", "ratings": "2000,2200,2500"}

Database = Literal["masters", "lichess"]


class ExplorerUnavailableError(Exception):
	"""The explorer cannot be used, e.g. because no token is configured."""


@dataclass(frozen=True)
class MoveStat:
	"""How often a move was played from a position, and how those games ended."""

	san: str
	uci: str
	white: int
	draws: int
	black: int

	@property
	def games(self) -> int:
		"""Total games with this move."""
		return self.white + self.draws + self.black


def read_token() -> str:
	"""The token from the environment, or ExplorerUnavailableError with a helpful message."""
	token = os.environ.get(TOKEN_VARIABLE, "").strip()
	if not token:
		raise ExplorerUnavailableError(
			f"{TOKEN_VARIABLE} is not set. Add it to .env to use the explorer; "
			"without it, choose side lines from the other sources."
		)
	return token


class ExplorerClient:
	"""Queries the explorer with caching; one request per second at most (HttpClient)."""

	def __init__(self, http: HttpClient, cache: JsonCache, token: str) -> None:
		self._http = http
		self._cache = cache
		self._token = token

	def moves(self, database: Database, uci_moves: Sequence[str]) -> list[MoveStat]:
		"""Moves played after `uci_moves`, most popular first."""
		params = {"play": ",".join(uci_moves), **(PLAYER_FILTERS if database == "lichess" else {})}
		url = f"{EXPLORER_URL}/{database}?{urllib.parse.urlencode(params)}"
		data = self._cache.get(f"explorer:{url}")
		if data is None:
			data = self._http.get_json(url, headers={"Authorization": f"Bearer {self._token}"})
			self._cache.put(f"explorer:{url}", data)
		return [_move_stat(move) for move in data.get("moves", [])]


def _move_stat(move: dict[str, Any]) -> MoveStat:
	return MoveStat(move["san"], move["uci"], move["white"], move["draws"], move["black"])
