"""HTTP routes for user settings. Storage only, so the router uses the repository directly."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.runtime import get_session

from .repository import SettingsRepository
from .schemas import UserSettings

router = APIRouter(prefix="/settings", tags=["settings"])


def get_repository(session: Annotated[Session, Depends(get_session)]) -> SettingsRepository:
	"""The settings repository for this request."""
	return SettingsRepository(session)


Repository = Annotated[SettingsRepository, Depends(get_repository)]


@router.get("")
def get_settings(repository: Repository) -> UserSettings:
	"""The current settings (defaults until something is saved)."""
	return repository.load()


@router.put("")
def put_settings(settings: UserSettings, repository: Repository) -> UserSettings:
	"""Replace all settings."""
	return repository.save(settings)
