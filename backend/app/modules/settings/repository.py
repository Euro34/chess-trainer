"""Reading and writing the settings row."""

from pydantic import ValidationError
from sqlalchemy.orm import Session

from .models import SETTINGS_ROW_ID, UserSettingsRow
from .schemas import UserSettings


class SettingsRepository:
	"""The settings row, or the defaults when none is stored."""

	def __init__(self, session: Session) -> None:
		self._session = session

	def load(self) -> UserSettings:
		"""Stored settings; defaults if none are stored or a stored value is no longer valid."""
		row = self._session.get(UserSettingsRow, SETTINGS_ROW_ID)
		if row is None:
			return UserSettings()
		try:
			return UserSettings.model_validate(
				{
					"board_theme": row.board_theme,
					"sound": row.sound,
					"animation_speed": row.animation_speed,
				}
			)
		except ValidationError:
			return UserSettings()

	def save(self, settings: UserSettings) -> UserSettings:
		"""Replace the stored settings."""
		self._session.merge(UserSettingsRow(id=SETTINGS_ROW_ID, **settings.model_dump()))
		self._session.commit()
		return settings
