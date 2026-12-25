"""Explorer: token handling and caching."""

import json
import urllib.request
from pathlib import Path

import pytest

from tools.content.explorer import (
	TOKEN_VARIABLE,
	ExplorerClient,
	ExplorerUnavailableError,
	read_token,
)
from tools.content.http import HttpClient, JsonCache

TOKEN = "lip_example_not_real"
RESPONSE = {"moves": [{"san": "Bc5", "uci": "f8c5", "white": 5, "draws": 3, "black": 2}]}


def test_missing_token_raises_helpful_error(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.delenv(TOKEN_VARIABLE, raising=False)
	with pytest.raises(ExplorerUnavailableError, match=TOKEN_VARIABLE):
		read_token()


def test_blank_token_counts_as_missing(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setenv(TOKEN_VARIABLE, "   ")
	with pytest.raises(ExplorerUnavailableError):
		read_token()


def test_token_goes_in_header_not_url_and_result_is_cached(tmp_path: Path) -> None:
	requests: list[urllib.request.Request] = []

	def opener(request: urllib.request.Request, timeout: float) -> bytes:
		requests.append(request)
		return json.dumps(RESPONSE).encode()

	http = HttpClient(opener=opener, sleep=lambda _: None)
	client = ExplorerClient(http, JsonCache(tmp_path), TOKEN)
	first = client.moves("masters", ["e2e4", "e7e5"])
	second = client.moves("masters", ["e2e4", "e7e5"])

	assert len(requests) == 1
	assert TOKEN not in requests[0].full_url
	assert requests[0].get_header("Authorization") == f"Bearer {TOKEN}"
	assert first == second
	assert first[0].san == "Bc5"
	assert first[0].games == 10
	assert not any(TOKEN in path.read_text() for path in tmp_path.iterdir())


def test_lichess_database_adds_player_filters(tmp_path: Path) -> None:
	urls: list[str] = []

	def opener(request: urllib.request.Request, timeout: float) -> bytes:
		urls.append(request.full_url)
		return b'{"moves": []}'

	client = ExplorerClient(
		HttpClient(opener=opener, sleep=lambda _: None), JsonCache(tmp_path), TOKEN
	)
	assert client.moves("lichess", ["e2e4"]) == []
	assert "speeds=" in urls[0]
	assert "ratings=" in urls[0]


def test_shares_count_moves_that_are_not_listed(tmp_path: Path) -> None:
	answer = {"white": 60, "draws": 0, "black": 40, **RESPONSE}

	def opener(request: urllib.request.Request, timeout: float) -> bytes:
		assert "ratings=0%2C1000" in request.full_url
		return json.dumps(answer).encode()

	http = HttpClient(opener=opener, sleep=lambda _: None)
	stats = ExplorerClient(http, JsonCache(tmp_path), TOKEN).beginner_stats(["e2e4"])
	assert stats.games == 100
	assert [move.games for move in stats.moves] == [10]
