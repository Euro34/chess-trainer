"""A small HTTP client for the content tools: polite rate limiting, retries and a disk cache."""

import hashlib
import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# A generic client name: the tools never send personal details to outside services.
USER_AGENT = "chess-trainer-content-tools/0.1 (local study project)"
DEFAULT_MIN_INTERVAL_SECONDS = 1.0
DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_RETRY_WAIT_SECONDS = 60.0
CONNECTION_RETRY_WAIT_SECONDS = 5.0
RETRY_STATUSES = frozenset({429, 503})
MAX_ATTEMPTS = 3

Opener = Callable[[urllib.request.Request, float], bytes]


class HttpError(Exception):
	"""A request failed. The message never contains request headers (they may hold a token)."""


def _default_opener(request: urllib.request.Request, timeout: float) -> bytes:
	with urllib.request.urlopen(request, timeout=timeout) as response:
		body: bytes = response.read()
		return body


def _retry_wait(error: urllib.error.HTTPError) -> float:
	header = error.headers.get("Retry-After") if error.headers else None
	try:
		return float(header) if header else DEFAULT_RETRY_WAIT_SECONDS
	except ValueError:
		return DEFAULT_RETRY_WAIT_SECONDS


@dataclass
class HttpClient:
	"""One request at a time, at most one per `min_interval_seconds`; waits on 429 and 503."""

	min_interval_seconds: float = DEFAULT_MIN_INTERVAL_SECONDS
	opener: Opener = _default_opener
	sleep: Callable[[float], None] = time.sleep
	clock: Callable[[], float] = time.monotonic
	_last_request: float | None = field(default=None, init=False)

	def get(self, url: str, headers: Mapping[str, str] | None = None) -> bytes:
		"""Fetch `url`. Raises HttpError with the status and URL, never the headers."""
		request_headers = {"User-Agent": USER_AGENT, **(headers or {})}
		for attempt in range(1, MAX_ATTEMPTS + 1):
			self._wait_for_turn()
			request = urllib.request.Request(url, headers=request_headers)
			try:
				return self.opener(request, DEFAULT_TIMEOUT_SECONDS)
			except urllib.error.HTTPError as error:
				if error.code in RETRY_STATUSES and attempt < MAX_ATTEMPTS:
					self.sleep(_retry_wait(error))
					continue
				raise HttpError(f"HTTP {error.code} for {url}") from None
			except (urllib.error.URLError, TimeoutError, OSError) as error:
				# Usually a passing network problem; try again before giving up.
				if attempt < MAX_ATTEMPTS:
					self.sleep(CONNECTION_RETRY_WAIT_SECONDS)
					continue
				raise HttpError(f"cannot reach {url}: {error.__class__.__name__}") from None
		raise HttpError(f"gave up on {url} after {MAX_ATTEMPTS} attempts")

	def get_json(self, url: str, headers: Mapping[str, str] | None = None) -> Any:
		"""Fetch and decode JSON."""
		return json.loads(self.get(url, headers))

	def _wait_for_turn(self) -> None:
		now = self.clock()
		if self._last_request is not None:
			remaining = self.min_interval_seconds - (now - self._last_request)
			if remaining > 0:
				self.sleep(remaining)
		self._last_request = self.clock()


class JsonCache:
	"""JSON values on disk, keyed by any string. Used so repeated runs do not refetch."""

	def __init__(self, directory: Path) -> None:
		self._directory = directory

	def _path(self, key: str) -> Path:
		digest = hashlib.sha256(key.encode("utf-8")).hexdigest()
		return self._directory / f"{digest}.json"

	def get(self, key: str) -> Any | None:
		"""The cached value, or None."""
		path = self._path(key)
		if not path.is_file():
			return None
		return json.loads(path.read_text(encoding="utf-8"))

	def put(self, key: str, value: Any) -> None:
		"""Store a value."""
		self._directory.mkdir(parents=True, exist_ok=True)
		self._path(key).write_text(json.dumps(value, indent="\t"), encoding="utf-8")
