"""The Chess.com client: URLs, ETags, status codes and the parsing of one game."""

import gzip
from typing import Any

import pytest

from app.modules.game_analysis.chesscom import (
	ChessComClient,
	RetryPolicy,
	normalise_username,
	parse_game,
	user_agent,
)
from app.modules.game_analysis.http import CachedResponse, _response
from app.modules.game_analysis.source import SkippedGame, SourceError, SourceGame
from tests.chesscom_fixtures import (
	ARCHIVES_URL,
	GIUOCO,
	ME,
	FakeTransport,
	MemoryCache,
	archives_body,
	game,
	month_body,
	month_url,
	pgn_text,
)

RETRY = RetryPolicy(retries=2, backoff_seconds=1.0)


def client(
	transport: FakeTransport, cache: MemoryCache | None = None, contact: str = ""
) -> tuple[ChessComClient, list[float]]:
	sleeps: list[float] = []
	return (
		ChessComClient(transport, cache or MemoryCache(), contact, RETRY, sleeps.append),
		sleeps,
	)


def parsed(raw: dict[str, Any]) -> SourceGame:
	result = parse_game(raw, ME)
	assert isinstance(result, SourceGame)
	return result


def skipped(raw: dict[str, Any]) -> str:
	result = parse_game(raw, ME)
	assert isinstance(result, SkippedGame)
	return result.reason


# --- usernames and identification -------------------------------------------------------------


@pytest.mark.parametrize("name", ["Test_Player", "a", "x-y-z", "A1"])
def test_valid_usernames_are_lower_cased(name: str) -> None:
	assert normalise_username(name) == name.lower()


@pytest.mark.parametrize("name", ["", "a b", "../x", "x/y", "name?q=1", "é", "a" * 51, "a%2F"])
def test_unsafe_usernames_are_rejected(name: str) -> None:
	with pytest.raises(ValueError, match="username"):
		normalise_username(name)


def test_user_agent_has_contact_only_when_configured() -> None:
	assert user_agent("") == "chess-trainer/0.1 (personal local app)"
	assert user_agent("   ") == "chess-trainer/0.1 (personal local app)"
	assert user_agent("me@example.test") == "chess-trainer/0.1 (+me@example.test)"


# --- archives and months ---------------------------------------------------------------------


def test_archives_are_newest_first_and_requested_with_user_agent() -> None:
	transport = FakeTransport()
	transport.add(ARCHIVES_URL, body=archives_body(["2026/10", "2026/12", "2026/11"]))
	source, _ = client(transport)
	assert source.archive_ids("Test_Player") == ["2026/12", "2026/11", "2026/10"]
	url, headers = transport.requests[0]
	assert url == ARCHIVES_URL
	assert headers["User-Agent"].startswith("chess-trainer/0.1")


def test_only_https_api_chess_com_urls_are_requested() -> None:
	transport = FakeTransport()
	transport.add(ARCHIVES_URL, body=archives_body(["2026/12"]))
	transport.add(month_url("2026/12"), body=month_body([]))
	source, _ = client(transport)
	source.archive(ME, source.archive_ids(ME)[0])
	assert all(url.startswith("https://api.chess.com/pub/") for url, _ in transport.requests)


def test_archive_urls_for_another_host_or_player_are_refused() -> None:
	transport = FakeTransport()
	body = b'{"archives": ["https://evil.example/pub/player/test_player/games/2026/12"]}'
	transport.add(ARCHIVES_URL, body=body)
	source, _ = client(transport)
	with pytest.raises(SourceError) as error:
		source.archive_ids(ME)
	assert error.value.code == "bad_response"


def test_unknown_player_is_404() -> None:
	source, _ = client(FakeTransport())
	with pytest.raises(SourceError) as error:
		source.archive_ids(ME)
	assert (error.value.status_code, error.value.code) == (404, "player_not_found")


def test_missing_month_is_empty() -> None:
	source, _ = client(FakeTransport())
	archive = source.archive(ME, "2026/12")
	assert archive.games == []


def test_gone_is_reported_and_not_retried() -> None:
	transport = FakeTransport()
	transport.add(ARCHIVES_URL, status=410)
	source, sleeps = client(transport)
	with pytest.raises(SourceError) as error:
		source.archive_ids(ME)
	assert error.value.code == "source_gone"
	assert len(transport.requests) == 1
	assert sleeps == []


def test_429_backs_off_then_succeeds() -> None:
	transport = FakeTransport()
	transport.add(ARCHIVES_URL, status=429)
	transport.add(ARCHIVES_URL, status=429, retry_after="7")
	transport.add(ARCHIVES_URL, body=archives_body(["2026/12"]))
	source, sleeps = client(transport)
	assert source.archive_ids(ME) == ["2026/12"]
	# Exponential backoff (1 s, then 2 s), but never shorter than Retry-After.
	assert sleeps == [1.0, 7.0]


def test_429_gives_up_after_the_retries() -> None:
	transport = FakeTransport()
	transport.add(ARCHIVES_URL, status=429)
	source, sleeps = client(transport)
	with pytest.raises(SourceError) as error:
		source.archive_ids(ME)
	assert (error.value.status_code, error.value.code) == (503, "rate_limited")
	assert len(transport.requests) == RETRY.retries + 1
	assert sleeps == [1.0, 2.0]


def test_etag_is_sent_and_304_reuses_the_cached_body() -> None:
	cache = MemoryCache()
	url = month_url("2026/12")
	body = month_body([game(1)])
	cache.items[url] = CachedResponse('"v1"', "Tue, 01 Dec 2026 10:00:00 GMT", body)
	transport = FakeTransport()
	transport.add(url, status=304)
	source, _ = client(transport, cache)
	archive = source.archive(ME, "2026/12")
	assert transport.requests[0][1]["If-None-Match"] == '"v1"'
	assert len(archive.games) == 1
	assert archive.last_modified is not None
	assert archive.last_modified.day == 1


def test_200_stores_the_response_with_its_validators() -> None:
	cache = MemoryCache()
	url = month_url("2026/12")
	transport = FakeTransport()
	transport.add(
		url, body=month_body([]), etag='"v2"', last_modified="Wed, 02 Dec 2026 10:00:00 GMT"
	)
	source, _ = client(transport, cache)
	source.archive(ME, "2026/12")
	assert cache.items[url].etag == '"v2"'


def test_last_modified_is_used_without_an_etag() -> None:
	cache = MemoryCache()
	url = month_url("2026/12")
	cache.items[url] = CachedResponse(None, "Tue, 01 Dec 2026 10:00:00 GMT", month_body([]))
	transport = FakeTransport()
	transport.add(url, status=304)
	source, _ = client(transport, cache)
	source.archive(ME, "2026/12")
	assert transport.requests[0][1]["If-Modified-Since"] == "Tue, 01 Dec 2026 10:00:00 GMT"


def test_network_failure_and_server_errors_are_source_errors() -> None:
	class Broken(FakeTransport):
		def get(self, url: str, headers: Any) -> Any:
			raise OSError("down")

	source, _ = client(Broken())
	with pytest.raises(SourceError) as error:
		source.archive_ids(ME)
	assert error.value.code == "source_unavailable"
	transport = FakeTransport()
	transport.add(ARCHIVES_URL, status=500)
	source, _ = client(transport)
	with pytest.raises(SourceError) as error:
		source.archive_ids(ME)
	assert error.value.code == "source_error"


def test_invalid_json_is_a_bad_response() -> None:
	transport = FakeTransport()
	transport.add(ARCHIVES_URL, body=b"<html>")
	source, _ = client(transport)
	with pytest.raises(SourceError) as error:
		source.archive_ids(ME)
	assert error.value.code == "bad_response"


def test_gzip_bodies_are_decoded() -> None:
	response = _response(200, [("Content-Encoding", "gzip")], gzip.compress(b'{"a": 1}'))
	assert response.body == b'{"a": 1}'


# --- one game ----------------------------------------------------------------------------------


def test_a_won_game_as_white() -> None:
	result = parsed(game(1, color="white", winner="white", ratings=(1510, 1490)))
	assert result.my_color == "white"
	assert result.result == "win"
	assert (result.my_rating, result.opponent_rating) == (1510, 1490)
	assert result.opponent == "opponent_1"
	assert result.moves_uci[:2] == ("e2e4", "e7e5")
	assert result.termination == "resigned"


def test_a_lost_game_as_black_reports_my_termination() -> None:
	result = parsed(game(2, color="black", winner="white", loss_code="checkmated"))
	assert (result.my_color, result.result, result.termination) == ("black", "loss", "checkmated")


@pytest.mark.parametrize(
	"code", ["agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient"]
)
def test_draw_codes_are_draws(code: str) -> None:
	result = parsed(game(3, winner=None, draw_code=code))
	assert result.result == "draw"
	assert result.termination == code


def test_username_matching_ignores_case() -> None:
	raw = game(4)
	raw["white"]["username"] = "Test_PLAYER"
	assert parsed(raw).my_color == "white"


@pytest.mark.parametrize(
	("time_control", "expected"),
	[
		("60", "bullet"),
		("120+1", "bullet"),
		("180", "blitz"),
		("180+2", "blitz"),
		("300+5", "blitz"),
		("600", "rapid"),
		("900+10", "rapid"),
		("1/86400", "daily"),
		("odd", "unknown"),
	],
)
def test_time_class_is_derived_when_missing(time_control: str, expected: str) -> None:
	raw = game(5, time_control=time_control, drop=["time_class"])
	assert parsed(raw).time_class == expected


def test_time_class_field_wins_when_present() -> None:
	assert parsed(game(6, time_control="60", extra={"time_class": "rapid"})).time_class == "rapid"


def test_missing_rated_is_unknown() -> None:
	assert parsed(game(7, drop=["rated"])).rated is None
	assert parsed(game(8, extra={"rated": False})).rated is False


def test_missing_ratings_are_none() -> None:
	result = parsed(game(9, ratings=(None, 1400)))
	assert (result.my_rating, result.opponent_rating) == (None, 1400)


def test_missing_rules_is_standard_chess() -> None:
	assert parsed(game(10, drop=["rules"])).result == "win"


def test_variants_are_skipped() -> None:
	assert skipped(game(11, extra={"rules": "chess960"})) == "variant"


def test_custom_start_positions_are_skipped() -> None:
	fen = "4k3/8/8/8/8/8/4P3/4K3 w - - 0 1"
	assert skipped(game(12, extra={"initial_setup": fen})) == "custom_start"
	assert skipped(game(13, extra={"pgn": pgn_text(["e3"], "1-0", fen)})) == "custom_start"


def test_games_without_moves_are_skipped() -> None:
	assert skipped(game(14, extra={"pgn": '[Result "1-0"]\n\n1-0'})) == "no_moves"
	assert skipped(game(15, drop=["pgn"])) == "no_moves"


def test_unreadable_pgn_is_skipped() -> None:
	assert skipped(game(16, extra={"pgn": "1. e4 e5 2. Qxf7 Ke7 *"})) == "unreadable"


def test_games_of_other_players_are_skipped() -> None:
	raw = game(17)
	raw["white"]["username"] = "someone_else"
	assert skipped(raw) == "player_not_in_game"


def test_conflicting_results_are_skipped() -> None:
	assert skipped(game(18, winner="white", extra={"pgn": pgn_text(GIUOCO, "0-1")})) == (
		"result_mismatch"
	)
	raw = game(19)
	raw["black"]["result"] = "win"
	assert skipped(raw) == "result_mismatch"


@pytest.mark.parametrize("field_name", ["url", "end_time", "time_control", "white", "black"])
def test_missing_required_fields_are_skipped(field_name: str) -> None:
	assert skipped(game(20, drop=[field_name])) == "missing_fields"
