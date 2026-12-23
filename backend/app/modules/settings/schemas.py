"""User settings as the API sends and receives them."""

from typing import Literal

from pydantic import BaseModel

type BoardTheme = Literal["green", "brown", "blue", "grey"]
type AnimationSpeed = Literal["off", "fast", "normal", "slow"]


class UserSettings(BaseModel):
	"""Preferences that apply to every board. The colour theme stays in the browser, because
	it must apply before any request is made."""

	board_theme: BoardTheme = "green"
	sound: bool = True
	animation_speed: AnimationSpeed = "normal"
