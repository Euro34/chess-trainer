"""Lichess Opening Explorer (optional): move popularity for choosing realistic side lines.

The token comes only from the LICHESS_TOKEN environment variable. It is sent in a header,
never in a URL, and never printed, logged or stored. Popularity numbers help the author choose
course lines and are never written into courses. Trap files are the one place that stores them
(see trap_finder.py).
"""

import os
import urllib.parse
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal

from .http import HttpClient, JsonCache

EXPLORER_URL = "https://explorer.lichess.org"
TOKEN_VARIABLE = "LICHESS_TOKEN"
# Player games filtered to serious time controls and stronger players.
PLAYER_FILTERS = {"speeds": "blitz,rapid,classical", "ratings": "2000,2200,2500"}
# The two lowest rating bands the explorer has: 0-999 and 1000-1199.
BEGINNER_FILTERS = {"speeds": "blitz,rapid,classical", "ratings": "0,1000"}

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

	def white_score(self) -> float:
		"""White's share of the points, 0 to 1 (a draw is half a point)."""
		return (self.white + self.draws / 2) / self.games


@dataclass(frozen=True)
class PositionStats:
	"""A position in beginners' games."""

	# All games, also those with moves too rare to be listed (the explorer lists about 12).
	games: int
	moves: tuple[MoveStat, ...]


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
		return [_move_stat(move) for move in self._fetch(url).get("moves", [])]

	def beginner_stats(self, uci_moves: Sequence[str]) -> PositionStats:
		"""What players rated below 1200 play after `uci_moves`, most popular first."""
		data = self._fetch(self.beginner_url(uci_moves))
		moves = (_move_stat(move) for move in data["moves"])
		return PositionStats(
			games=data["white"] + data["draws"] + data["black"],
			moves=tuple(move for move in moves if move.games),
		)

	def is_cached(self, uci_moves: Sequence[str]) -> bool:
		"""Whether `beginner_stats` can answer without a request."""
		return self._cache.get(f"explorer:{self.beginner_url(uci_moves)}") is not None

	def _fetch(self, url: str) -> dict[str, Any]:
		data: dict[str, Any] | None = self._cache.get(f"explorer:{url}")
		if data is None:
			data = self._http.get_json(url, headers={"Authorization": f"Bearer {self._token}"})
			self._cache.put(f"explorer:{url}", data)
		return data

	@staticmethod
	def beginner_url(uci_moves: Sequence[str]) -> str:
		"""The request for a position in games below 1200, without example games."""
		params = {
			"play": ",".join(uci_moves),
			**BEGINNER_FILTERS,
			"topGames": "0",
			"recentGames": "0",
		}
		return f"{EXPLORER_URL}/lichess?{urllib.parse.urlencode(params)}"


def _move_stat(move: dict[str, Any]) -> MoveStat:
	return MoveStat(move["san"], move["uci"], move["white"], move["draws"], move["black"])
