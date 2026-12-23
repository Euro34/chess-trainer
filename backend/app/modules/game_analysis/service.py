"""The My Games service: imports, engine checks and reports."""

import json
from collections.abc import Sequence
from typing import Literal

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.errors import AppError
from app.modules.openings.service import OpeningsService

from .chesscom import API_ROOT, ChessComClient, RetryPolicy, normalise_username
from .engine_check import EngineCheckSettings, run_engine_check
from .importer import ImportRequest, as_filter, run_import, stored_time_class
from .jobs import JobBusyError, JobContext, JobState, JobWork
from .models import GamePlayer, ImportedGame
from .report import (
	CourseLinks,
	GameFacts,
	add_previews,
	course_follow,
	course_moves,
	game_rows,
	labelled,
	link_courses,
	opening_row,
	opening_rows,
	repeated_mistakes,
	split_name,
	stats_out,
	train_next,
)
from .repository import DatabaseResponseCache, GameRepository
from .schemas import (
	AnalysisCoverage,
	AnalysisResultOut,
	CourseRefOut,
	CurrentJob,
	DeleteResult,
	ImportIn,
	ImportResultOut,
	JobErrorOut,
	JobOut,
	OpeningDetailOut,
	OpeningRowOut,
	PlayerOut,
	ReportOut,
	SideSummary,
	SkipCount,
	TimeClassCount,
)
from .source import Color, SkipReason, TimeClass, as_time_class
from .state import MyGamesState
from .summaries import AnalysisSummary, ImportSummary, JobResult

HTTP_NOT_FOUND = 404
HTTP_CONFLICT = 409
HTTP_UNPROCESSABLE = 422
HTTP_SERVICE_UNAVAILABLE = 503
COLORS: tuple[Color, ...] = ("white", "black")


class MyGamesService:
	"""Bound to one request's session; background jobs open sessions of their own."""

	def __init__(
		self,
		repository: GameRepository,
		state: MyGamesState,
		openings: OpeningsService,
		sessions: sessionmaker[Session],
		settings: Settings,
	) -> None:
		self._repository = repository
		self._state = state
		self._openings = openings
		self._sessions = sessions
		self._settings = settings

	# --- players and jobs ---------------------------------------------------------------------

	def players(self) -> list[PlayerOut]:
		"""Every imported username, latest import first."""
		counts = self._repository.game_counts()
		return [
			_player_out(player, counts.get(player.username, 0))
			for player in self._repository.players()
		]

	def start_import(self, request: ImportIn) -> JobOut:
		"""Start importing in the background. The only code path that calls Chess.com."""
		import_request = ImportRequest(
			username=_username(request.username),
			count=request.count,
			time_class=request.time_class,
			rated_only=request.rated_only,
		)
		state, settings, sessions = self._state, self._settings, self._sessions

		def work(context: JobContext) -> JobResult:
			with sessions() as session:
				client = ChessComClient(
					state.transport,
					DatabaseResponseCache(session, state.clock),
					settings.chesscom_contact,
					RetryPolicy(
						settings.my_games_rate_limit_retries,
						settings.my_games_rate_limit_backoff_seconds,
					),
					state.sleep,
				)
				return run_import(
					client, GameRepository(session), import_request, context, state.clock
				)

		return self._start("import", import_request.username, work)

	def start_analysis(self, username: str) -> JobOut:
		"""Start the engine check of a player's selected games in the background."""
		player = self._player(username)
		factory = self._state.evaluator_factory
		if factory is None:
			raise AppError(
				HTTP_SERVICE_UNAVAILABLE, "engine_unavailable", "No chess engine is available."
			)
		check = EngineCheckSettings(
			nodes=self._settings.my_games_engine_nodes,
			eval_ply=self._settings.my_games_eval_ply,
			mistake_window_plies=self._settings.my_games_mistake_window_plies,
			mistake_loss_cp=self._settings.my_games_mistake_loss_cp,
		)
		sessions = self._sessions
		player_settings = (
			player.username,
			player.requested_count,
			player.time_class,
			player.rated_only,
		)

		def work(context: JobContext) -> JobResult:
			name, count, time_class, rated_only = player_settings
			with sessions() as session, factory() as evaluator:
				repository = GameRepository(session)
				games = repository.recent_games(
					name, count, stored_time_class(as_filter(time_class)), rated_only
				)
				return run_engine_check(repository, games, evaluator, check, context)

		return self._start("analysis", player.username, work)

	def current_job(self) -> CurrentJob:
		"""The running job or the last one."""
		state = self._state.jobs.current()
		return CurrentJob(job=_job_out(state) if state else None)

	def job(self, job_id: int) -> JobOut:
		"""One job by id."""
		state = self._state.jobs.get(job_id)
		if state is None:
			raise AppError(HTTP_NOT_FOUND, "job_not_found", "No such job.")
		return _job_out(state)

	def cancel_job(self, job_id: int) -> JobOut:
		"""Ask a running job to stop."""
		state = self._state.jobs.cancel(job_id)
		if state is None:
			raise AppError(HTTP_NOT_FOUND, "job_not_found", "No such job.")
		return _job_out(state)

	def delete_player(self, username: str) -> DeleteResult:
		"""Delete everything imported for a username."""
		name = _username(username)
		running = self._state.jobs.current()
		if running and running.status == "running" and running.username == name:
			raise AppError(
				HTTP_CONFLICT, "job_running", "Stop the running job for this player first."
			)
		deleted = self._repository.delete_player(name, f"{API_ROOT}{name}/")
		self._repository.commit()
		self._state.descriptions.forget(name)
		return DeleteResult(deleted_games=deleted)

	# --- reports ------------------------------------------------------------------------------

	def report(self, username: str, time_class: TimeClass | None) -> ReportOut:
		"""Summary, opening table, engine coverage and suggestions for the selected games."""
		player = self._player(username)
		selected = self._selected(player)
		games = [game for game in selected if time_class is None or game.time_class == time_class]
		facts = self._facts(player.username, games)
		min_games = self._settings.my_games_min_games_for_label
		rows = self._decorate(opening_rows(facts, min_games))
		mistakes = self._repository.mistakes([game.id for game in games])
		return ReportOut(
			player=_player_out(player, len(selected)),
			time_class=time_class,
			time_classes=_time_class_counts(selected),
			games=len(games),
			sides=[
				SideSummary(
					color=color,
					stats=stats_out([item for item in facts if item.color == color], min_games),
				)
				for color in COLORS
			],
			strongest=labelled(rows, "strong"),
			weakest=labelled(rows, "needs_work"),
			openings=rows,
			analysis=self._coverage(games),
			train_next=train_next(facts, rows, mistakes),
			min_games_for_label=min_games,
		)

	def opening(
		self,
		username: str,
		color: Color,
		family: str,
		variation: str | None,
		time_class: TimeClass | None,
	) -> OpeningDetailOut:
		"""One opening for one colour. `variation` None = whole family; '' = family name only."""
		player = self._player(username)
		games = [
			game
			for game in self._selected(player)
			if time_class is None or game.time_class == time_class
		]
		facts = [
			item
			for item in self._facts(player.username, games)
			if item.color == color
			and item.family == family
			and (variation is None or item.variation == (variation or None))
		]
		if not facts:
			raise AppError(HTTP_NOT_FOUND, "opening_not_found", "No games with this opening.")
		min_games = self._settings.my_games_min_games_for_label
		row = opening_row(
			facts,
			color,
			family,
			variation or None,
			min_games,
			with_variations=variation is None,
		)
		(row,) = self._decorate([row])
		return OpeningDetailOut(
			row=row,
			mistakes=repeated_mistakes(self._repository.mistakes([item.game.id for item in facts])),
			courses=course_follow(facts),
			deviations=course_moves(facts, "me"),
			uncovered=course_moves(facts, "opponent"),
			games=game_rows(facts),
		)

	# --- helpers ------------------------------------------------------------------------------

	def _start(self, kind: Literal["import", "analysis"], username: str, work: JobWork) -> JobOut:
		try:
			return _job_out(self._state.jobs.start(kind, username, work))
		except JobBusyError:
			raise AppError(
				HTTP_CONFLICT, "job_running", "Another import or engine check is still running."
			) from None

	def _player(self, username: str) -> GamePlayer:
		player = self._repository.player(_username(username))
		if player is None:
			raise AppError(
				HTTP_NOT_FOUND, "player_not_imported", "No games imported for this name."
			)
		return player

	def _selected(self, player: GamePlayer) -> Sequence[ImportedGame]:
		"""The latest import's games: its count, time class and rated filter."""
		return self._repository.recent_games(
			player.username,
			player.requested_count,
			stored_time_class(as_filter(player.time_class)),
			player.rated_only,
		)

	def _facts(self, username: str, games: Sequence[ImportedGame]) -> list[GameFacts]:
		facts: list[GameFacts] = []
		cache = self._state.descriptions
		for game in games:
			description = cache.get(username, game.url)
			if description is None:
				color: Color = "white" if game.my_color == "white" else "black"
				description = self._openings.describe_game(game.moves_uci.split(), color)
				cache.put(username, game.url, description)
			family, variation = split_name(
				description.opening.name if description.opening else None
			)
			facts.append(
				GameFacts(game, description.opening, family, variation, description.traces)
			)
		return facts

	def _decorate(self, rows: list[OpeningRowOut]) -> list[OpeningRowOut]:
		"""Add our course links and board previews to opening rows."""
		return add_previews(link_courses(rows, self._course_links()), self._openings.opening_fen)

	def _course_links(self) -> CourseLinks:
		"""Our courses by colour and family, from the name of each course's start position."""
		links: CourseLinks = {}
		for course in self._openings.course_openings():
			family, _ = split_name(course.opening_name)
			if course.opening_name and (course.side, family) not in links:
				links[(course.side, family)] = CourseRefOut(
					course_id=course.course_id, course_name=course.course_name
				)
		return links

	def _coverage(self, games: Sequence[ImportedGame]) -> AnalysisCoverage:
		nodes = self._settings.my_games_engine_nodes
		return AnalysisCoverage(
			checked=sum(1 for game in games if game.analysed_nodes == nodes),
			total=len(games),
			engine_available=self._state.evaluator_factory is not None,
			nodes=nodes,
			eval_ply=self._settings.my_games_eval_ply,
			mistake_loss_cp=self._settings.my_games_mistake_loss_cp,
		)


def _username(username: str) -> str:
	try:
		return normalise_username(username)
	except ValueError as error:
		raise AppError(HTTP_UNPROCESSABLE, "invalid_username", str(error)) from None


def _player_out(player: GamePlayer, stored_games: int) -> PlayerOut:
	skipped: dict[SkipReason, int] = json.loads(player.skipped_json)
	return PlayerOut(
		username=player.username,
		source=player.source,
		last_import_at=player.last_import_at,
		data_updated_at=player.data_updated_at,
		requested_count=player.requested_count,
		time_class=as_filter(player.time_class),
		rated_only=player.rated_only,
		found=player.found,
		skipped=_skip_counts(skipped),
		rated_unknown=player.rated_unknown,
		stored_games=stored_games,
	)


def _skip_counts(skipped: dict[SkipReason, int]) -> list[SkipCount]:
	return [SkipCount(reason=reason, count=count) for reason, count in sorted(skipped.items())]


def _time_class_counts(games: Sequence[ImportedGame]) -> list[TimeClassCount]:
	counts: dict[TimeClass, int] = {}
	for game in games:
		time_class = as_time_class(game.time_class)
		counts[time_class] = counts.get(time_class, 0) + 1
	return [TimeClassCount(time_class=key, games=value) for key, value in sorted(counts.items())]


def _job_out(state: JobState) -> JobOut:
	result = state.result
	return JobOut(
		id=state.id,
		kind=state.kind,
		username=state.username,
		status=state.status,
		done=state.done,
		total=state.total,
		message=state.message,
		started_at=state.started_at,
		finished_at=state.finished_at,
		import_result=(
			ImportResultOut(
				requested=result.requested,
				found=result.found,
				new=result.new,
				skipped=_skip_counts(result.skipped),
				filtered_out=result.filtered_out,
				rated_unknown=result.rated_unknown,
				archives_read=result.archives_read,
			)
			if isinstance(result, ImportSummary)
			else None
		),
		analysis_result=(
			AnalysisResultOut.model_validate(result, from_attributes=True)
			if isinstance(result, AnalysisSummary)
			else None
		),
		error=JobErrorOut(code=state.error.code, message=state.error.message)
		if state.error
		else None,
	)
