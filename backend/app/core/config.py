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
	# Random opening player: how often the bot leaves the repertoire (at most once per game) ...
	play_surprise_rate: float = Field(default=0.25, ge=0, le=1)
	# ... on which of its turns at the latest (never on its first), and how bad the move may be.
	play_surprise_latest_turn: int = Field(default=5, ge=2)
	play_surprise_max_loss_cp: int = Field(default=150, gt=0)
	# How many engine moves the surprise is chosen from.
	play_surprise_candidates: int = Field(default=12, ge=2)
	# Moves the user plays after a surprise before the position is evaluated.
	play_followup_moves: int = Field(default=3, ge=1)
	# Evaluation answers: equal up to the first limit, clearly better or worse from the second.
	# An answer in the next band is accepted this close to its limit.
	play_equal_cp: int = Field(default=30, gt=0)
	play_clear_cp: int = Field(default=100, gt=0)
	play_band_tolerance_cp: int = Field(default=15, ge=0)
	# FSRS aims for this probability of remembering a line when it comes due.
	review_desired_retention: float = Field(default=0.9, gt=0, lt=1)
	# My Games (Chess.com import). The contact is optional: if set, it goes only into the
	# User-Agent so Chess.com can reach the owner; it is never logged or stored.
	chesscom_contact: str = Field(default="", repr=False)
	my_games_request_timeout_seconds: float = Field(default=20.0, gt=0)
	# After HTTP 429: wait backoff * 2**attempt seconds (or Retry-After), up to this many retries.
	my_games_rate_limit_retries: int = Field(default=3, ge=0)
	my_games_rate_limit_backoff_seconds: float = Field(default=5.0, ge=0)
	# "Strong" / "Needs work" only with at least this many games and an interval excluding 0.
	my_games_min_games_for_label: int = Field(default=10, ge=2)
	# Engine check of imported games: its own engine process, one thread, fixed nodes.
	my_games_engine_nodes: int = Field(default=150_000, gt=0)
	my_games_engine_time_limit_seconds: float = Field(default=5.0, gt=0)
	# Evaluate my position after this many plies (20 = after move 10) ...
	my_games_eval_ply: int = Field(default=20, gt=0)
	# ... and flag my moves within these first plies that lose more than this.
	my_games_mistake_window_plies: int = Field(default=20, gt=0)
	my_games_mistake_loss_cp: int = Field(default=100, gt=0)
	log_level: str = Field(default="INFO")


@lru_cache
def get_settings() -> Settings:
	"""Return the process-wide settings, loaded once."""
	return Settings()
