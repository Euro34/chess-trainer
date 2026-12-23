"""Database access for My Games. The only place that writes its tables."""

import zlib
from collections.abc import Callable, Sequence
from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from .http import CachedResponse
from .models import GameMistake, GamePlayer, HttpCacheEntry, ImportedGame, PositionEval
from .source import SourceGame


class GameRepository:
	"""Queries and writes on imported games, within one session."""

	def __init__(self, session: Session) -> None:
		self._session = session

	def players(self) -> Sequence[GamePlayer]:
		"""Every imported username, latest import first."""
		query = select(GamePlayer).order_by(GamePlayer.last_import_at.desc())
		return self._session.scalars(query).all()

	def player(self, username: str) -> GamePlayer | None:
		"""One imported username."""
		return self._session.get(GamePlayer, username)

	def game_counts(self) -> dict[str, int]:
		"""Stored games per username."""
		query = select(ImportedGame.username, func.count()).group_by(ImportedGame.username)
		return {row[0]: row[1] for row in self._session.execute(query)}

	def save_player(self, player: GamePlayer) -> None:
		"""Insert or update a player's import record."""
		self._session.merge(player)

	def add_games(self, username: str, games: Sequence[SourceGame]) -> int:
		"""Store games not already stored for this username; returns how many were new."""
		urls = {game.url for game in games}
		existing = set(
			self._session.scalars(
				select(ImportedGame.url).where(
					ImportedGame.username == username, ImportedGame.url.in_(urls)
				)
			)
		)
		new = [game for game in games if game.url not in existing]
		self._session.add_all(_row(username, game) for game in new)
		return len(new)

	def recent_games(
		self, username: str, limit: int, time_class: str | None, rated_only: bool
	) -> Sequence[ImportedGame]:
		"""The latest stored games that match an import's filters, newest first.

		Games whose rated status is unknown are kept: the source did not say they were casual.
		"""
		query = select(ImportedGame).where(ImportedGame.username == username)
		if time_class is not None:
			query = query.where(ImportedGame.time_class == time_class)
		if rated_only:
			query = query.where(ImportedGame.rated.is_not(False))
		query = query.order_by(ImportedGame.end_time.desc(), ImportedGame.id.desc()).limit(limit)
		return self._session.scalars(query).all()

	def mistakes(self, game_ids: Sequence[int]) -> Sequence[GameMistake]:
		"""Engine-found mistakes of these games."""
		query = select(GameMistake).where(GameMistake.game_id.in_(game_ids))
		return self._session.scalars(query.order_by(GameMistake.game_id, GameMistake.ply)).all()

	def save_analysis(
		self,
		game: ImportedGame,
		nodes: int,
		evaluation: tuple[int, int | None, int] | None,
		mistakes: Sequence[GameMistake],
	) -> None:
		"""Replace a game's engine results. `evaluation` is (cp, mate, ply) from my side."""
		self._session.execute(delete(GameMistake).where(GameMistake.game_id == game.id))
		game.analysed_nodes = nodes
		game.eval_cp, game.eval_mate, game.eval_ply = evaluation or (None, None, None)
		self._session.add_all(mistakes)

	def position_eval(self, key: str, nodes: int) -> PositionEval | None:
		"""A cached engine evaluation."""
		return self._session.get(PositionEval, (key, nodes))

	def save_position_eval(self, evaluation: PositionEval) -> None:
		"""Cache an engine evaluation."""
		self._session.merge(evaluation)

	def delete_player(self, username: str, cached_url_prefix: str) -> int:
		"""Delete a username's games, engine results, import record and cached responses.

		Returns how many games were deleted.
		"""
		game_ids = select(ImportedGame.id).where(ImportedGame.username == username)
		count = self._session.scalar(
			select(func.count()).select_from(ImportedGame).where(ImportedGame.username == username)
		)
		self._session.execute(delete(GameMistake).where(GameMistake.game_id.in_(game_ids)))
		self._session.execute(delete(ImportedGame).where(ImportedGame.username == username))
		self._session.execute(delete(GamePlayer).where(GamePlayer.username == username))
		self._session.execute(
			delete(HttpCacheEntry).where(
				HttpCacheEntry.url.startswith(cached_url_prefix, autoescape=True)
			)
		)
		return count or 0

	def commit(self) -> None:
		"""Commit the session."""
		self._session.commit()


class DatabaseResponseCache:
	"""ResponseCache stored in the http_cache table, committed straight away."""

	def __init__(self, session: Session, clock: Callable[[], datetime]) -> None:
		self._session = session
		self._clock = clock

	def load(self, url: str) -> CachedResponse | None:
		"""The stored response for a URL."""
		entry = self._session.get(HttpCacheEntry, url)
		if entry is None:
			return None
		return CachedResponse(entry.etag, entry.last_modified, zlib.decompress(entry.body))

	def store(self, url: str, response: CachedResponse) -> None:
		"""Replace the stored response for a URL."""
		self._session.merge(
			HttpCacheEntry(
				url=url,
				etag=response.etag,
				last_modified=response.last_modified,
				body=zlib.compress(response.body),
				fetched_at=self._clock(),
			)
		)
		self._session.commit()


def _row(username: str, game: SourceGame) -> ImportedGame:
	return ImportedGame(
		username=username,
		url=game.url,
		end_time=game.end_time,
		my_color=game.my_color,
		my_rating=game.my_rating,
		opponent=game.opponent,
		opponent_rating=game.opponent_rating,
		result=game.result,
		termination=game.termination,
		time_class=game.time_class,
		time_control=game.time_control,
		rated=game.rated,
		moves_uci=" ".join(game.moves_uci),
		analysed_nodes=None,
		eval_ply=None,
		eval_cp=None,
		eval_mate=None,
	)
