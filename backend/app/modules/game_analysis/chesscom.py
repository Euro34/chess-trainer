"""Chess.com Published Data API client (https://www.chess.com/news/view/published-data-api).

Only ever calls https://api.chess.com/pub/..., one request at a time, with ETag revalidation.
The monthly archive format does not document `time_class`, `rated` or `initial_setup`, so each
is optional here: the time class falls back to the time control, the start position to the PGN.
"""

import io
import json
import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import cast

import chess
import chess.pgn

from app.chess_core.positions import position_key

from .http import HTTP_NOT_MODIFIED, CachedResponse, HttpTransport, ResponseCache
from .source import (
	TIME_CLASSES,
	Archive,
	Color,
	GameResult,
	SkippedGame,
	SourceError,
	SourceGame,
	TimeClass,
	as_time_class,
)

API_ROOT = "https://api.chess.com/pub/player/"
# Chess.com does not publish its username rules. This allows every name we know of while
# keeping anything that could change the URL's meaning out of it.
USERNAME = re.compile(r"^[A-Za-z0-9_-]{1,50}$")
ARCHIVE_ID = re.compile(r"^(\d{4})/(\d{2})$")
APP_USER_AGENT = "chess-trainer/0.1"

HTTP_OK = 200
HTTP_NOT_FOUND = 404
HTTP_GONE = 410
HTTP_TOO_MANY_REQUESTS = 429
HTTP_BAD_GATEWAY = 502
HTTP_SERVICE_UNAVAILABLE = 503

# Chess.com's game-length estimate (base + 40 increments) decides the class; this is our
# reading of how its time classes split, used only when a game has no `time_class` field.
INCREMENT_MOVES = 40
BULLET_BELOW_SECONDS = 180
BLITZ_BELOW_SECONDS = 600
DAILY_MARKER = "/"
WIN = "win"
PGN_RESULTS: dict[str, Color | None] = {"1-0": "white", "0-1": "black", "1/2-1/2": None}
STANDARD_START = position_key(chess.Board())


def normalise_username(username: str) -> str:
	"""Lower-case a valid username, or raise ValueError before it can reach a URL."""
	if not USERNAME.fullmatch(username):
		raise ValueError("A username has 1-50 letters, digits, '_' or '-'.")
	return username.lower()


def user_agent(contact: str) -> str:
	"""Identify the app; add the owner's contact only if they configured one."""
	clean = contact.strip()
	return f"{APP_USER_AGENT} (+{clean})" if clean else f"{APP_USER_AGENT} (personal local app)"


@dataclass(frozen=True)
class RetryPolicy:
	"""How to back off after HTTP 429."""

	retries: int
	backoff_seconds: float


class ChessComClient:
	"""The GameSource for Chess.com. Archive ids are 'YYYY/MM'."""

	name = "Chess.com"

	def __init__(
		self,
		transport: HttpTransport,
		cache: ResponseCache,
		contact: str,
		retry: RetryPolicy,
		sleep: Callable[[float], None] = time.sleep,
	) -> None:
		self._transport = transport
		self._cache = cache
		self._user_agent = user_agent(contact)
		self._retry = retry
		self._sleep = sleep

	def archive_ids(self, username: str) -> list[str]:
		"""Months with games, newest first (the API lists them oldest first)."""
		player = normalise_username(username)
		body, _ = self._get(f"{API_ROOT}{player}/games/archives", missing="player")
		listed = _json_object(body).get("archives")
		if not isinstance(listed, list):
			raise _bad_response()
		prefix = f"{API_ROOT}{player}/games/"
		ids: list[str] = []
		for url in listed:
			# Only follow archive URLs of this player on this host, whatever the response says.
			if not isinstance(url, str) or not url.lower().startswith(prefix):
				raise _bad_response()
			archive_id = url[len(prefix) :]
			if not ARCHIVE_ID.fullmatch(archive_id):
				raise _bad_response()
			ids.append(archive_id)
		return sorted(ids, reverse=True)

	def archive(self, username: str, archive_id: str) -> Archive:
		"""One month of games. A month the API no longer has counts as empty."""
		player = normalise_username(username)
		if not ARCHIVE_ID.fullmatch(archive_id):
			raise ValueError(f"Not an archive id: {archive_id!r}")
		url = f"{API_ROOT}{player}/games/{archive_id}"
		try:
			body, last_modified = self._get(url, missing="month")
		except _MissingError:
			return Archive(games=[], last_modified=None)
		games = _json_object(body).get("games")
		if not isinstance(games, list):
			raise _bad_response()
		parsed = [
			parse_game(cast(Mapping[str, object], raw), player)
			if isinstance(raw, dict)
			else SkippedGame("missing_fields", None)
			for raw in games
		]
		return Archive(games=parsed, last_modified=last_modified)

	def _get(self, url: str, missing: str) -> tuple[bytes, datetime | None]:
		cached = self._cache.load(url)
		headers = {"User-Agent": self._user_agent, "Accept": "application/json"}
		if cached and cached.etag:
			headers["If-None-Match"] = cached.etag
		elif cached and cached.last_modified:
			headers["If-Modified-Since"] = cached.last_modified
		for attempt in range(self._retry.retries + 1):
			try:
				response = self._transport.get(url, headers)
			except OSError:
				raise SourceError(
					HTTP_BAD_GATEWAY, "source_unavailable", "Could not reach Chess.com."
				) from None
			if response.status != HTTP_TOO_MANY_REQUESTS:
				break
			if attempt == self._retry.retries:
				raise SourceError(
					HTTP_SERVICE_UNAVAILABLE,
					"rate_limited",
					"Chess.com asked us to slow down. Try again in a few minutes.",
				)
			self._sleep(_retry_delay(response.headers, self._retry, attempt))
		last_modified = _parse_http_date(response.headers.get("last-modified"))
		if response.status == HTTP_NOT_MODIFIED and cached is not None:
			return cached.body, _parse_http_date(cached.last_modified)
		if response.status == HTTP_OK:
			self._cache.store(
				url,
				CachedResponse(
					response.headers.get("etag"),
					response.headers.get("last-modified"),
					response.body,
				),
			)
			return response.body, last_modified
		if response.status == HTTP_NOT_FOUND:
			if missing == "player":
				raise SourceError(
					HTTP_NOT_FOUND, "player_not_found", "Chess.com has no player with that name."
				)
			raise _MissingError
		if response.status == HTTP_GONE:
			raise SourceError(
				HTTP_BAD_GATEWAY,
				"source_gone",
				"Chess.com says this address is gone and must not be requested again.",
			)
		raise SourceError(
			HTTP_BAD_GATEWAY, "source_error", f"Chess.com answered with HTTP {response.status}."
		)


class _MissingError(Exception):
	"""HTTP 404 for something that may legitimately not exist (a month)."""


def _retry_delay(headers: Mapping[str, str], retry: RetryPolicy, attempt: int) -> float:
	"""Retry-After when it is a number of seconds, otherwise exponential backoff."""
	after = headers.get("retry-after", "")
	exponential = retry.backoff_seconds * 2**attempt
	return max(float(after), exponential) if after.isdigit() else exponential


def _parse_http_date(value: str | None) -> datetime | None:
	if not value:
		return None
	try:
		return parsedate_to_datetime(value).astimezone(UTC)
	except TypeError, ValueError:
		return None


def _json_object(body: bytes) -> dict[str, object]:
	try:
		data = json.loads(body)
	except json.JSONDecodeError, UnicodeDecodeError:
		raise _bad_response() from None
	if not isinstance(data, dict):
		raise _bad_response()
	return cast(dict[str, object], data)


def _bad_response() -> SourceError:
	return SourceError(HTTP_BAD_GATEWAY, "bad_response", "Chess.com sent data we cannot read.")


# --- one game ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Player:
	username: str
	rating: int | None
	result: str


def parse_game(raw: Mapping[str, object], username: str) -> SourceGame | SkippedGame:
	"""Turn one game of a monthly archive into a SourceGame, or say why it is skipped."""
	end_time = _timestamp(raw.get("end_time"))
	url, pgn, time_control = raw.get("url"), raw.get("pgn"), raw.get("time_control")
	white, black = _player(raw.get("white")), _player(raw.get("black"))
	if (
		end_time is None
		or not isinstance(url, str)
		or not url.startswith("https://")
		or not isinstance(time_control, str)
		or white is None
		or black is None
	):
		return SkippedGame("missing_fields", end_time)
	if raw.get("rules", "chess") != "chess":
		return SkippedGame("variant", end_time)
	if not isinstance(pgn, str):
		return SkippedGame("no_moves", end_time)
	game = chess.pgn.read_game(io.StringIO(pgn))
	if game is None or game.errors:
		return SkippedGame("unreadable", end_time)
	start = raw.get("initial_setup")
	if game.headers.get("Variant", "Standard") != "Standard":
		return SkippedGame("variant", end_time)
	if position_key(game.board()) != STANDARD_START or (
		isinstance(start, str) and start and _start_key(start) != STANDARD_START
	):
		return SkippedGame("custom_start", end_time)
	moves = tuple(move.uci() for move in game.mainline_moves())
	if not moves:
		return SkippedGame("no_moves", end_time)
	if white.username == username:
		my_color: Color = "white"
	elif black.username == username:
		my_color = "black"
	else:
		return SkippedGame("player_not_in_game", end_time)
	if white.result == WIN and black.result == WIN:
		return SkippedGame("result_mismatch", end_time)
	winner: Color | None = (
		"white" if white.result == WIN else "black" if black.result == WIN else None
	)
	if not _pgn_agrees(game.headers.get("Result", "*"), winner):
		return SkippedGame("result_mismatch", end_time)
	rated = raw.get("rated")
	me, opponent = (white, black) if my_color == "white" else (black, white)
	return SourceGame(
		url=url,
		end_time=end_time,
		my_color=my_color,
		my_rating=me.rating,
		opponent=opponent.username,
		opponent_rating=opponent.rating,
		result=_my_result(winner, my_color),
		termination=me.result if me.result != WIN else opponent.result,
		time_class=_time_class(raw.get("time_class"), time_control),
		time_control=time_control,
		rated=rated if isinstance(rated, bool) else None,
		moves_uci=moves,
	)


def _pgn_agrees(pgn_result: str, winner: Color | None) -> bool:
	"""The PGN Result tag, when it has one, must tell the same story as the result codes."""
	return pgn_result not in PGN_RESULTS or PGN_RESULTS[pgn_result] == winner


def _my_result(winner: Color | None, my_color: Color) -> GameResult:
	if winner is None:
		return "draw"
	return "win" if winner == my_color else "loss"


def _player(value: object) -> _Player | None:
	if not isinstance(value, dict):
		return None
	data = cast(dict[str, object], value)
	name, rating, result = data.get("username"), data.get("rating"), data.get("result")
	if not isinstance(name, str) or not isinstance(result, str):
		return None
	usable_rating = rating if isinstance(rating, int) and not isinstance(rating, bool) else None
	return _Player(name.lower(), usable_rating, result)


def _timestamp(value: object) -> datetime | None:
	if not isinstance(value, int) or isinstance(value, bool):
		return None
	return datetime.fromtimestamp(value, UTC)


def _start_key(fen: str) -> str | None:
	try:
		return position_key(chess.Board(fen))
	except ValueError:
		return None


def _time_class(value: object, time_control: str) -> TimeClass:
	"""The game's own time class when present, else one derived from the time control."""
	if isinstance(value, str) and value in TIME_CLASSES:
		return as_time_class(value)
	if DAILY_MARKER in time_control:
		return "daily"
	base, _, increment = time_control.partition("+")
	if not base.isdigit() or (increment and not increment.isdigit()):
		return "unknown"
	estimate = int(base) + INCREMENT_MOVES * int(increment or 0)
	if estimate < BULLET_BELOW_SECONDS:
		return "bullet"
	return "blitz" if estimate < BLITZ_BELOW_SECONDS else "rapid"
