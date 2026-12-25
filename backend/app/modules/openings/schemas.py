"""Request and response models of the openings API (they become the frontend's types)."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from .content.schema import SourceUse

# Long enough for any opening line plus a refutation; stops absurd requests early.
MAX_MOVES_PER_REQUEST = 300

UciMove = Annotated[str, Field(pattern=r"^[a-h][1-8][a-h][1-8][qrbn]?$", examples=["e2e4"])]
Side = Literal["white", "black"]
TrainingMode = Literal["learn", "practice", "mixed", "review"]
JudgeResult = Literal[
	"expected",
	"side_line",
	"other_opening",
	"known_mistake",
	"move_order",
	"playable",
	"engine_mistake",
	"unknown",
]


class MoveOut(BaseModel):
	"""A move in both notations: UCI for the board, SAN for people."""

	uci: str
	san: str


class AiProvenanceOut(BaseModel):
	"""The text was written by AI and has no source."""

	origin: Literal["ai"]


class SourcedProvenanceOut(BaseModel):
	"""The text paraphrases a source page that supports it."""

	origin: Literal["sourced"]
	source_id: str
	source_name: str
	url: str
	retrieved_at: date


ProvenanceOut = Annotated[AiProvenanceOut | SourcedProvenanceOut, Field(discriminator="origin")]


class TextOut(BaseModel):
	"""Text shown to the user, with where it came from."""

	text: str
	provenance: ProvenanceOut


class NoteOut(TextOut):
	"""A note shown when the move at `ply` is played."""

	ply: int


class LineListItem(BaseModel):
	"""A line as listed in a course."""

	id: str
	name: str
	kind: Literal["main", "side"]
	parent_line_id: str | None
	# First ply where the line leaves its parent; None for the main line.
	branch_ply: int | None
	# The move played at branch_ply, i.e. the move that starts this line.
	branch_move: MoveOut | None
	move_count: int


class CourseListItem(BaseModel):
	"""A course in the course list."""

	id: str
	name: str
	side: Side
	eco_codes: list[str]
	main_line_id: str
	line_count: int


class CourseDetail(CourseListItem):
	"""A course with its summary and all lines in display order."""

	summary: TextOut
	# The position after the moves every line shares: where the course starts.
	start_fen: str
	lines: list[LineListItem]


class LineSummaryOut(BaseModel):
	"""The explanation shown when a line is finished."""

	why_good: TextOut
	main_idea: TextOut
	plans: TextOut | None


class MoveSourceOut(BaseModel):
	"""Where the line's moves up to `up_to_ply` come from."""

	source_id: str
	source_name: str
	locator: str
	up_to_ply: int
	# True when the move is the engine's choice because no reference source lists it.
	engine_choice: bool


class LineDetail(LineListItem):
	"""Everything the trainer shows about a line (listed mistakes stay on the server)."""

	course_id: str
	side: Side
	moves: list[MoveOut]
	notes: list[NoteOut]
	summary: LineSummaryOut
	move_sources: list[MoveSourceOut]


class TrainingPosition(BaseModel):
	"""Where training stands. Sent in full with every request, so the API keeps no state."""

	course_id: str
	line_id: str
	mode: TrainingMode
	# Every move played from the starting position, both sides, in UCI.
	moves: Annotated[list[UciMove], Field(max_length=MAX_MOVES_PER_REQUEST)]


class JudgeMoveRequest(TrainingPosition):
	"""The trained side's new move in the position after `moves`."""

	move: UciMove


class LineRef(BaseModel):
	"""Points at a line of the current course."""

	id: str
	name: str


class OpeningRef(BaseModel):
	"""An opening outside this course: another course, or a name from the opening tables."""

	name: str
	eco: str | None
	# Our course for it, if any: one that reaches this position, or one about the same opening.
	course_id: str | None
	course_name: str | None
	line_id: str | None
	course_match: Literal["position", "opening"] | None


class MistakeOut(BaseModel):
	"""A mistake listed in the content, with the moves that punish it."""

	title: str
	reason: str
	refutation: list[MoveOut]
	provenance: ProvenanceOut


class EngineOut(BaseModel):
	"""What the engine found. Scores are centipawns from the trained side's point of view."""

	engine_name: str
	depth: int
	best_move: MoveOut
	best_score_cp: int
	best_mate: int | None
	move_score_cp: int
	move_mate: int | None
	loss_cp: int
	# True when the loss is above the playable limit (JUDGE_PLAYABLE_LOSS_CP).
	costly: bool
	# The engine's best answer to the played move, playable on the board.
	reply: MoveOut | None


class OpponentReply(BaseModel):
	"""The move the app plays for the opponent next."""

	move: MoveOut
	note: NoteOut | None


class TrainingProgress(BaseModel):
	"""Where the line stands after this answer."""

	# The line followed from here: the request's line, or the side line when continuing there.
	line_id: str
	# How many of the line's moves have been played. The next expected move is
	# moves[line_ply] of the line. After a transposition this differs from the number of moves
	# on the board, so the client must use this value.
	line_ply: int
	line_complete: bool
	opponent_reply: OpponentReply | None
	# Lines of this course that pass through the current position.
	candidate_line_ids: list[str]


class JudgeMoveResponse(BaseModel):
	"""The verdict on a move. `result` says which of the optional fields are filled."""

	result: JudgeResult
	counts_as_mistake: bool
	move: MoveOut
	# The line's own move in this position (for every result except `expected`).
	expected_move: MoveOut | None
	# expected: the note for this move. Not set after a transposition (`resynced`).
	note: NoteOut | None
	resynced: bool
	side_line: LineRef | None
	# False in review mode: a due line cannot be swapped for another one.
	continue_allowed: bool
	other_opening: OpeningRef | None
	mistake: MistakeOut | None
	# Set for playable, engine_mistake, move_order and other_opening (whenever the engine can
	# answer): for other_opening it gives the evaluation where that opening's position is reached.
	engine: EngineOut | None
	# Only for `expected`: the training continues. Otherwise the move must be taken back.
	progress: TrainingProgress | None


class OpponentMoveResponse(TrainingProgress):
	"""The opponent's next move, e.g. White's first move when the trained side is Black."""


class SourceOut(BaseModel):
	"""A source of moves or explanations, with its licence as checked on its own site."""

	id: str
	name: str
	url: str
	license: str
	license_url: str
	checked_at: date
	used_for: list[SourceUse]
	# Sourced texts, across all courses, that cite this source.
	sourced_text_count: int


class CourseTextCounts(BaseModel):
	"""How many texts of a course are sourced and how many AI-written."""

	course_id: str
	course_name: str
	sourced: int
	ai: int


class SourcesResponse(BaseModel):
	"""Everything the sources page shows."""

	sources: list[SourceOut]
	courses: list[CourseTextCounts]
	total_sourced: int
	total_ai: int
