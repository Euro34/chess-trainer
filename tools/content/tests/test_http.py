"""HttpClient: rate limiting, retries, and errors that never reveal headers."""

import urllib.error
import urllib.request
from email.message import Message
from pathlib import Path

import pytest

from tools.content.http import (
	CONNECTION_RETRY_WAIT_SECONDS,
	MAX_ATTEMPTS,
	USER_AGENT,
	HttpClient,
	HttpError,
	JsonCache,
)

URL = "https://example.test/data"
SECRET = "secret-token-value"


class FakeClock:
	"""A clock that only moves when the client sleeps."""

	def __init__(self) -> None:
		self.now = 0.0
		self.sleeps: list[float] = []

	def time(self) -> float:
		return self.now

	def sleep(self, seconds: float) -> None:
		self.sleeps.append(seconds)
		self.now += seconds


def http_error(code: int, retry_after: str | None = None) -> urllib.error.HTTPError:
	headers = Message()
	if retry_after is not None:
		headers["Retry-After"] = retry_after
	return urllib.error.HTTPError(URL, code, "error", headers, None)


def make_client(
	responses: list[bytes | Exception], clock: FakeClock
) -> tuple[HttpClient, list[urllib.request.Request]]:
	requests: list[urllib.request.Request] = []

	def opener(request: urllib.request.Request, timeout: float) -> bytes:
		requests.append(request)
		response = responses.pop(0)
		if isinstance(response, Exception):
			raise response
		return response

	client = HttpClient(opener=opener, sleep=clock.sleep, clock=clock.time)
	return client, requests


def test_sends_generic_user_agent_and_extra_headers() -> None:
	clock = FakeClock()
	client, requests = make_client([b"ok"], clock)
	assert client.get(URL, headers={"Accept": "text/plain"}) == b"ok"
	assert requests[0].get_header("User-agent") == USER_AGENT
	assert requests[0].get_header("Accept") == "text/plain"


def test_waits_between_requests() -> None:
	clock = FakeClock()
	client, _ = make_client([b"a", b"b"], clock)
	client.get(URL)
	client.get(URL)
	assert clock.sleeps == [client.min_interval_seconds]


def test_retries_after_429_using_retry_after() -> None:
	clock = FakeClock()
	client, requests = make_client([http_error(429, "7"), b"ok"], clock)
	assert client.get(URL) == b"ok"
	assert len(requests) == 2
	assert 7.0 in clock.sleeps


def test_retries_connection_errors() -> None:
	clock = FakeClock()
	client, _ = make_client([urllib.error.URLError("down"), b"ok"], clock)
	assert client.get(URL) == b"ok"
	assert CONNECTION_RETRY_WAIT_SECONDS in clock.sleeps


def test_gives_up_after_max_attempts() -> None:
	clock = FakeClock()
	client, requests = make_client([http_error(503)] * MAX_ATTEMPTS, clock)
	with pytest.raises(HttpError, match="HTTP 503"):
		client.get(URL)
	assert len(requests) == MAX_ATTEMPTS


def test_other_statuses_fail_at_once_without_headers_in_message() -> None:
	clock = FakeClock()
	client, requests = make_client([http_error(401)], clock)
	with pytest.raises(HttpError) as raised:
		client.get(URL, headers={"Authorization": f"Bearer {SECRET}"})
	assert len(requests) == 1
	assert SECRET not in str(raised.value)
	assert raised.value.__cause__ is None
	assert raised.value.__suppress_context__


def test_json_cache_round_trip(tmp_path: Path) -> None:
	cache = JsonCache(tmp_path / "cache")
	assert cache.get("key") is None
	cache.put("key", {"moves": [1, 2]})
	assert cache.get("key") == {"moves": [1, 2]}
	assert cache.get("other") is None
