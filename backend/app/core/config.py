"""Application settings, read from environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
	"""Runtime configuration. Every field can be overridden by an environment variable."""

	model_config = SettingsConfigDict(env_file=None, extra="ignore")

	content_dir: Path = Field(default=Path("/content"), description="Read-only content root.")
	database_url: str = Field(default="sqlite:////data/chess-trainer.db")
	engine_path: str = Field(default="/usr/games/stockfish", description="UCI engine binary.")
	engine_probe_timeout_seconds: float = Field(default=10.0, gt=0)
	# Search limits. One thread and a fixed node count make results repeatable; the time
	# limit is only a safety stop, and a search it cuts off is never treated as normal.
	engine_nodes: int = Field(default=2_000_000, gt=0)
	engine_time_limit_seconds: float = Field(default=15.0, gt=0)
	engine_threads: int = Field(default=1, ge=1)
	engine_hash_mb: int = Field(default=16, ge=1)
	# Live judging uses a lighter search than the content check so answers come in about a
	# second (two searches per move). The time limit keeps the UI from hanging.
	judge_engine_nodes: int = Field(default=300_000, gt=0)
	judge_engine_time_limit_seconds: float = Field(default=4.0, gt=0)
	judge_engine_cache_size: int = Field(default=4096, ge=0)
	# A move outside the course losing at most this much is "playable"; more is a mistake.
	judge_playable_loss_cp: int = Field(default=50, ge=0)
	# FSRS aims for this probability of remembering a line when it comes due.
	review_desired_retention: float = Field(default=0.9, gt=0, lt=1)
	log_level: str = Field(default="INFO")


@lru_cache
def get_settings() -> Settings:
	"""Return the process-wide settings, loaded once."""
	return Settings()
