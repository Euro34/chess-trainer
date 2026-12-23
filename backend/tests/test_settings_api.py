"""GET and PUT /api/settings."""

from typing import Any

import pytest

from tests.conftest import ClientFactory

SETTINGS = "/api/settings"
DEFAULTS = {"board_theme": "green", "sound": True, "animation_speed": "normal"}


def test_defaults_until_something_is_saved(make_client: ClientFactory) -> None:
	assert make_client().get(SETTINGS).json() == DEFAULTS


def test_saved_settings_persist_across_restarts(make_client: ClientFactory) -> None:
	chosen = {"board_theme": "brown", "sound": False, "animation_speed": "off"}
	assert make_client().put(SETTINGS, json=chosen).json() == chosen
	assert make_client().get(SETTINGS).json() == chosen


@pytest.mark.parametrize(
	"change", [{"board_theme": "pink"}, {"animation_speed": "instant"}, {"sound": "loud"}]
)
def test_invalid_values_are_rejected(make_client: ClientFactory, change: dict[str, Any]) -> None:
	client = make_client()
	response = client.put(SETTINGS, json={**DEFAULTS, **change})
	assert response.status_code == 422
	assert response.json()["error"]["code"] == "validation_error"
	assert client.get(SETTINGS).json() == DEFAULTS


def test_reset_progress_keeps_settings(make_client: ClientFactory) -> None:
	client = make_client()
	chosen = {**DEFAULTS, "board_theme": "blue"}
	client.put(SETTINGS, json=chosen)
	client.delete("/api/progress")
	assert client.get(SETTINGS).json() == chosen
