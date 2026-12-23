"""The single row of user settings."""

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

SETTINGS_ROW_ID = 1
CHOICE_LENGTH = 16


class UserSettingsRow(Base):
	"""Board and sound preferences. There is one local user, so there is one row."""

	__tablename__ = "user_settings"

	id: Mapped[int] = mapped_column(primary_key=True)
	board_theme: Mapped[str] = mapped_column(String(CHOICE_LENGTH))
	sound: Mapped[bool]
	animation_speed: Mapped[str] = mapped_column(String(CHOICE_LENGTH))
