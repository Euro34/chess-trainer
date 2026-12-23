"""My Games tables. They hold imported games and engine results, never opening content:
opening names and course traces are worked out from the content each time a report is built.
"""

from datetime import datetime

from sqlalchemy import ForeignKey, LargeBinary, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base, UtcDateTime

USERNAME_LENGTH = 50
URL_LENGTH = 300
SHORT_TEXT = 32
POSITION_KEY_LENGTH = 100
FEN_LENGTH = 100
UCI_LENGTH = 5
SAN_LENGTH = 10


class GamePlayer(Base):
	"""A username whose games were imported, and the settings of its latest import."""

	__tablename__ = "game_players"

	username: Mapped[str] = mapped_column(String(USERNAME_LENGTH), primary_key=True)
	source: Mapped[str] = mapped_column(String(SHORT_TEXT))
	last_import_at: Mapped[datetime] = mapped_column(UtcDateTime)
	# Last-Modified of the newest archive: how fresh the source's data was when imported.
	data_updated_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
	requested_count: Mapped[int]
	time_class: Mapped[str] = mapped_column(String(SHORT_TEXT))
	rated_only: Mapped[bool]
	found: Mapped[int]
	# {"reason": count} of games the import could not use, as JSON.
	skipped_json: Mapped[str] = mapped_column(Text)
	rated_unknown: Mapped[int]


class ImportedGame(Base):
	"""One imported game from my side. De-duplicated by (username, url)."""

	__tablename__ = "imported_games"
	__table_args__ = (UniqueConstraint("username", "url", name="uq_imported_games_username_url"),)

	id: Mapped[int] = mapped_column(primary_key=True)
	username: Mapped[str] = mapped_column(String(USERNAME_LENGTH), index=True)
	url: Mapped[str] = mapped_column(String(URL_LENGTH))
	end_time: Mapped[datetime] = mapped_column(UtcDateTime, index=True)
	my_color: Mapped[str] = mapped_column(String(SHORT_TEXT))
	my_rating: Mapped[int | None]
	opponent: Mapped[str] = mapped_column(String(USERNAME_LENGTH))
	opponent_rating: Mapped[int | None]
	result: Mapped[str] = mapped_column(String(SHORT_TEXT))
	termination: Mapped[str] = mapped_column(String(SHORT_TEXT))
	time_class: Mapped[str] = mapped_column(String(SHORT_TEXT))
	time_control: Mapped[str] = mapped_column(String(SHORT_TEXT))
	rated: Mapped[bool | None]
	# Space-separated UCI moves of the whole game.
	moves_uci: Mapped[str] = mapped_column(Text)
	# Engine check: the node count it used (None = not checked yet) and my evaluation
	# after the configured ply, in centipawns or as moves to mate (positive = I mate).
	analysed_nodes: Mapped[int | None]
	eval_ply: Mapped[int | None]
	eval_cp: Mapped[int | None]
	eval_mate: Mapped[int | None]


class GameMistake(Base):
	"""One of my early moves that the engine check found to lose too much."""

	__tablename__ = "game_mistakes"

	id: Mapped[int] = mapped_column(primary_key=True)
	game_id: Mapped[int] = mapped_column(ForeignKey("imported_games.id"), index=True)
	ply: Mapped[int]
	position_key: Mapped[str] = mapped_column(String(POSITION_KEY_LENGTH))
	fen_before: Mapped[str] = mapped_column(String(FEN_LENGTH))
	uci: Mapped[str] = mapped_column(String(UCI_LENGTH))
	san: Mapped[str] = mapped_column(String(SAN_LENGTH))
	best_uci: Mapped[str | None] = mapped_column(String(UCI_LENGTH))
	best_san: Mapped[str | None] = mapped_column(String(SAN_LENGTH))
	loss_cp: Mapped[int]


class PositionEval(Base):
	"""Engine evaluations by position and node count, shared by every game (White's view)."""

	__tablename__ = "position_evals"

	position_key: Mapped[str] = mapped_column(String(POSITION_KEY_LENGTH), primary_key=True)
	nodes: Mapped[int] = mapped_column(primary_key=True)
	score_cp: Mapped[int]
	mate: Mapped[int | None]
	best_uci: Mapped[str | None] = mapped_column(String(UCI_LENGTH))


class HttpCacheEntry(Base):
	"""The last good response per URL, so a 304 Not Modified can reuse it (body zlib-compressed)."""

	__tablename__ = "http_cache"

	url: Mapped[str] = mapped_column(String(URL_LENGTH), primary_key=True)
	etag: Mapped[str | None] = mapped_column(String(URL_LENGTH))
	last_modified: Mapped[str | None] = mapped_column(String(SHORT_TEXT * 2))
	body: Mapped[bytes] = mapped_column(LargeBinary)
	fetched_at: Mapped[datetime] = mapped_column(UtcDateTime)
