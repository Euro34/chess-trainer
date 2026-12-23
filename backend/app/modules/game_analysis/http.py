"""A minimal HTTP GET over the standard library, and the response cache interface it uses."""

import gzip
import urllib.error
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol

HTTP_NOT_MODIFIED = 304


@dataclass(frozen=True)
class HttpResponse:
	"""Status, headers (lower-case names) and the decoded body."""

	status: int
	headers: Mapping[str, str]
	body: bytes


class HttpTransport(Protocol):
	"""Sends one GET request. Tests use a fake; the app uses UrllibTransport."""

	def get(self, url: str, headers: Mapping[str, str]) -> HttpResponse:
		"""Return the response for any status; raise OSError only for network failures."""
		...


@dataclass(frozen=True)
class CachedResponse:
	"""A stored response body and the validators to ask whether it changed."""

	etag: str | None
	last_modified: str | None
	body: bytes


class ResponseCache(Protocol):
	"""Keeps the last good response per URL so a 304 can reuse it."""

	def load(self, url: str) -> CachedResponse | None:
		"""The stored response, if any."""
		...

	def store(self, url: str, response: CachedResponse) -> None:
		"""Replace the stored response."""
		...


class _NoRedirects(urllib.request.HTTPRedirectHandler):
	"""Never follow a redirect: it could lead away from the one host we may call."""

	def redirect_request(self, *_: object, **__: object) -> None:
		return None


class UrllibTransport:
	"""GET with gzip, a timeout and no redirects."""

	def __init__(self, timeout_seconds: float) -> None:
		self._timeout = timeout_seconds
		self._opener = urllib.request.build_opener(_NoRedirects())

	def get(self, url: str, headers: Mapping[str, str]) -> HttpResponse:
		"""Send the request; HTTP errors become responses, network errors raise OSError."""
		# Callers pass only https URLs they validated, so no other scheme can reach urlopen.
		request = urllib.request.Request(
			url, headers={**headers, "Accept-Encoding": "gzip"}, method="GET"
		)
		try:
			with self._opener.open(request, timeout=self._timeout) as reply:
				return _response(reply.status, reply.headers.items(), reply.read())
		except urllib.error.HTTPError as error:
			return _response(error.code, error.headers.items(), error.read())


def _response(status: int, header_items: list[tuple[str, str]], raw: bytes) -> HttpResponse:
	headers = {name.lower(): value for name, value in header_items}
	body = gzip.decompress(raw) if headers.get("content-encoding") == "gzip" and raw else raw
	return HttpResponse(status, headers, body)
