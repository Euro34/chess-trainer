"""Request and response models of the My Games API (they become the frontend's types)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from .importer import TimeClassFilter
from .jobs import JobKind, JobStatus
from .source import Color, GameResult, SkipReason, TimeClass
from .stats import Label

ImportCount = Literal[50, 100, 200, 500]
Mover = Literal["me", "opponent"]
SuggestionKind = Literal["deviation", "needs_work", "mistake"]


class ImportIn(BaseModel):
	"""Import the latest `count` games of a Chess.com player that pass the filters."""

	username: str = Field(min_length=1, max_length=50, examples=["my_username"])
	count: ImportCount = 100
	time_class: TimeClassFilter = "all"
	rated_only: bool = True


class SkipCount(BaseModel):
	"""Games left out for one reason."""

	reason: SkipReason
	count: int


class ImportResultOut(BaseModel):
	"""What a finished import found."""

	requested: int
	found: int
	new: int
	skipped: list[SkipCount]
	filtered_out: int
	rated_unknown: int
	archives_read: int


class AnalysisResultOut(BaseModel):
	"""What a finished engine check did."""

	games: int
	analysed: int
	positions_evaluated: int
	positions_from_cache: int
	incomplete: int


class JobErrorOut(BaseModel):
	"""Why a job failed."""

	code: str
	message: str


class JobOut(BaseModel):
	"""A background job. Poll it until `status` is no longer `running`."""

	id: int
	kind: JobKind
	username: str
	status: JobStatus
	done: int
	total: int
	message: str
	started_at: datetime
	finished_at: datetime | None
	import_result: ImportResultOut | None
	analysis_result: AnalysisResultOut | None
	error: JobErrorOut | None


class CurrentJob(BaseModel):
	"""The running job or the last finished one, if any."""

	job: JobOut | None


class PlayerOut(BaseModel):
	"""An imported username and its latest import."""

	username: str
	source: str
	last_import_at: datetime
	# Last-Modified of the newest month the source sent: its data can lag behind real games.
	data_updated_at: datetime | None
	requested_count: int
	time_class: TimeClassFilter
	rated_only: bool
	found: int
	skipped: list[SkipCount]
	rated_unknown: int
	stored_games: int


class DeleteResult(BaseModel):
	"""How many games were deleted."""

	deleted_games: int


class IntervalOut(BaseModel):
	"""A 95% interval (from the Wilson score interval)."""

	low: float
	high: float


class EstimateOut(BaseModel):
	"""A mean over `n` values with its interval; both are null when `n` is 0."""

	n: int
	mean: float | None
	interval: IntervalOut | None


class ResultStatsOut(BaseModel):
	"""Results of a group of games, from my side."""

	games: int
	wins: int
	draws: int
	losses: int
	win_rate: float
	score: EstimateOut
	performance: EstimateOut
	# Performance in Elo points (about performance rating minus my rating), capped at +/-800.
	rating_difference: EstimateOut
	label: Label


class EvalStatsOut(BaseModel):
	"""Engine evaluation of my position after move 10, averaged over checked games.

	Games where the engine sees a forced mate are counted apart from the average.
	"""

	checked: int
	average_cp: float | None
	averaged_games: int
	mates_for_me: int
	mates_against_me: int


class CourseRefOut(BaseModel):
	"""One of our courses."""

	course_id: str
	course_name: str


class OpeningRowOut(BaseModel):
	"""One opening family (with its variations) or one variation, for one colour."""

	color: Color
	family: str
	# None for the family row itself, and for games named only by the family.
	variation: str | None
	eco_codes: list[str]
	stats: ResultStatsOut
	evaluation: EvalStatsOut
	variations: list[OpeningRowOut]
	# Our course for this family and colour, if we have one.
	course: CourseRefOut | None = None
	# The position the row's opening name describes, for a board preview; None if unnamed.
	preview_fen: str | None = None


class OpeningRefOut(BaseModel):
	"""An opening with enough evidence for a label."""

	color: Color
	family: str
	stats: ResultStatsOut


class SideSummary(BaseModel):
	"""Results with one colour."""

	color: Color
	stats: ResultStatsOut


class TimeClassCount(BaseModel):
	"""How many selected games have this time class."""

	time_class: TimeClass
	games: int


class AnalysisCoverage(BaseModel):
	"""How many selected games the engine has checked with the current settings."""

	checked: int
	total: int
	engine_available: bool
	nodes: int
	eval_ply: int
	mistake_loss_cp: int


class TrainSuggestionOut(BaseModel):
	"""Something to train next, with the reason it was suggested."""

	kind: SuggestionKind
	title: str
	reason: str
	color: Color
	family: str | None
	course_id: str | None
	line_id: str | None
	fen: str | None


class ReportOut(BaseModel):
	"""Everything the My Games page shows for one player."""

	player: PlayerOut
	time_class: TimeClass | None
	time_classes: list[TimeClassCount]
	games: int
	sides: list[SideSummary]
	strongest: list[OpeningRefOut]
	weakest: list[OpeningRefOut]
	openings: list[OpeningRowOut]
	analysis: AnalysisCoverage
	train_next: list[TrainSuggestionOut]
	min_games_for_label: int


class GameMoveOut(BaseModel):
	"""A move in both notations."""

	uci: str
	san: str


class RepeatedMistakeOut(BaseModel):
	"""One of my early moves the engine disliked, grouped by position and move."""

	fen: str
	ply: int
	played: GameMoveOut
	best: GameMoveOut | None
	count: int
	average_loss_cp: float


class CourseMoveGroupOut(BaseModel):
	"""Games that left a course with the same move in the same position."""

	course_id: str
	course_name: str
	line_id: str | None
	fen: str
	ply: int
	played: GameMoveOut
	course_moves: list[GameMoveOut]
	count: int


class CourseFollowOut(BaseModel):
	"""How games went in one course after reaching its starting position."""

	course_id: str
	course_name: str
	entered: int
	left_by_me: int
	left_by_opponent: int
	reached_line_end: int
	ended_in_course: int


class GameRowOut(BaseModel):
	"""One game, linking back to the source."""

	url: str
	end_time: datetime
	opponent: str
	opponent_rating: int | None
	my_rating: int | None
	result: GameResult
	termination: str
	time_class: TimeClass
	opening: str | None
	# False until the engine check has looked at this game.
	checked: bool
	eval_cp: int | None
	eval_mate: int | None


class OpeningDetailOut(BaseModel):
	"""One opening (family or variation) for one colour."""

	row: OpeningRowOut
	mistakes: list[RepeatedMistakeOut]
	courses: list[CourseFollowOut]
	deviations: list[CourseMoveGroupOut]
	uncovered: list[CourseMoveGroupOut]
	games: list[GameRowOut]
