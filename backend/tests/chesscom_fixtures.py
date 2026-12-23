"""Small invented games in the shape of Chess.com's monthly archive, and a fake HTTP server.

None of this data comes from Chess.com: names, ratings, URLs and games are made up.
"""

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import chess
import chess.pgn

from app.modules.game_analysis.http import CachedResponse, HttpResponse

ME = "test_player"
ROOT = "https://api.chess.com/pub/player"
ARCHIVES_URL = f"{ROOT}/{ME}/games/archives"
GIUOCO = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Bc5", "c3"]
TWO_KNIGHTS = ["e4", "e5", "Nf3", "Nc6", "Bc4", "Nf6", "d3"]
SICILIAN = ["e4", "c5", "Nf3"]
PGN_RESULT = {"white": "1-0", "black": "0-1", None: "1/2-1/2"}


def month_url(month: str) -> str:
	"""The archive URL for 'YYYY/MM'."""
	return f"{ROOT}/{ME}/games/{month}"


def pgn_text(moves: Sequence[str], result: str, fen: str | None = None) -> str:
	"""A PGN with the given SAN moves (from `fen` if given)."""
	board = chess.Board(fen) if fen else chess.Board()
	game = chess.pgn.Game()
	if fen:
		game.setup(board)
	node: chess.pgn.GameNode = game
	for san in moves:
		node = node.add_variation(board.parse_san(san))
		board.push(node.move)
	game.headers["Result"] = result
	return str(game)


def game(
	number: int,
	moves: Sequence[str] = GIUOCO,
	*,
	color: str = "white",
	winner: str | None = "white",
	end_time: datetime | None = None,
	draw_code: str = "agreed",
	loss_code: str = "resigned",
	ratings: tuple[int | None, int | None] = (1500, 1500),
	time_control: str = "180+2",
	extra: Mapping[str, Any] | None = None,
	drop: Sequence[str] = (),
) -> dict[str, Any]:
	"""One monthly-archive game. `ratings` are (mine, opponent's)."""
	opponent = f"opponent_{number}"
	white_name, black_name = (ME, opponent) if color == "white" else (opponent, ME)
	white_rating, black_rating = ratings if color == "white" else ratings[::-1]

	def side_result(side: str) -> str:
		if winner is None:
			return draw_code
		return "win" if winner == side else loss_code

	white: dict[str, Any] = {"username": white_name, "result": side_result("white")}
	black: dict[str, Any] = {"username": black_name, "result": side_result("black")}
	if white_rating is not None:
		white["rating"] = white_rating
	if black_rating is not None:
		black["rating"] = black_rating
	when = end_time or datetime(2026, 11, 1, tzinfo=UTC).replace(day=1 + number % 28)
	data: dict[str, Any] = {
		"url": f"https://www.chess.com/game/live/{number}",
		"pgn": pgn_text(moves, PGN_RESULT[winner]),
		"time_control": time_control,
		"end_time": int(when.timestamp()) + number,
		"rated": True,
		"time_class": "blitz",
		"rules": "chess",
		"white": white,
		"black": black,
	}
	data.update(extra or {})
	for key in drop:
		data.pop(key, None)
	return data


def month_body(games: Sequence[Mapping[str, Any]]) -> bytes:
	"""A monthly archive response body."""
	return json.dumps({"games": list(games)}).encode()


def archives_body(months: Sequence[str]) -> bytes:
	"""The archives list, oldest first like the real API."""
	return json.dumps({"archives": [month_url(month) for month in sorted(months)]}).encode()


@dataclass
class FakeTransport:
	"""Answers from a dict of URL -> list of responses (the last one repeats)."""

	routes: dict[str, list[HttpResponse]] = field(default_factory=dict)
	requests: list[tuple[str, dict[str, str]]] = field(default_factory=list)

	def add(self, url: str, status: int = 200, body: bytes = b"", **headers: str) -> None:
		"""Queue a response for a URL."""
		named = {name.replace("_", "-"): value for name, value in headers.items()}
		self.routes.setdefault(url, []).append(HttpResponse(status, named, body))

	def get(self, url: str, headers: Mapping[str, str]) -> HttpResponse:
		"""Return the next queued response, or 404."""
		self.requests.append((url, dict(headers)))
		queue = self.routes.get(url)
		if not queue:
			return HttpResponse(404, {}, b"")
		return queue.pop(0) if len(queue) > 1 else queue[0]


@dataclass
class MemoryCache:
	"""ResponseCache in a dict."""

	items: dict[str, CachedResponse] = field(default_factory=dict)

	def load(self, url: str) -> CachedResponse | None:
		return self.items.get(url)

	def store(self, url: str, response: CachedResponse) -> None:
		self.items[url] = response


def serve_months(
	transport: FakeTransport, months: Mapping[str, Sequence[Mapping[str, Any]]]
) -> None:
	"""Route the archives list and each month."""
	transport.add(ARCHIVES_URL, body=archives_body(list(months)))
	for month, games in months.items():
		transport.add(month_url(month), body=month_body(games), etag=f'"{month}"')
