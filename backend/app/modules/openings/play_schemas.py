"""Request and response models of the random opening player."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from .content.schema import Advantage
from .schemas import (
	MAX_MOVES_PER_REQUEST,
	EngineOut,
	MistakeOut,
	MoveOut,
	OpeningRef,
	Side,
	TextOut,
	UciMove,
)

MAX_SEED = 2**31 - 1
MAX_BLOCKS = 500
MAX_NAME_LENGTH = 200

# rated: nothing is said during the game and the result changes the rating.
# training: costly moves can be taken back and hints are allowed.
PlayMode = Literal["rated", "training"]
# How often the bot plays a trap or a blunder; the shares are in play_bot.py.
SurpriseFrequency = Literal["never", "sometimes", "often", "always"]

PlayResult = Literal[
	# Accepted: a move of a course, of the opening table, or any other sound move.
	"book",
	"theory",
	"playable",
	# Accepted only if the user keeps the move, otherwise to be taken back.
	"known_mistake",
	"engine_mistake",
	# The engine could not judge it. Accepted only once the courses have been left.
	"unknown",
	# Rated games: accepted without a verdict; the review gives it.
	"accepted",
]
EvaluationBand = Literal[
	"clearly_worse", "slightly_worse", "equal", "slightly_better", "clearly_better"
]
PositionKey = Annotated[str, Field(max_length=100)]
OpeningName = Annotated[str, Field(min_length=1, max_length=MAX_NAME_LENGTH)]


class BlockedMove(BaseModel):
	"""A move the bot must not play in this position, however it is reached."""

	position_key: PositionKey
	uci: UciMove


class BlockedReplies(BaseModel):
	"""What the bot must not play."""

	moves: Annotated[list[BlockedMove], Field(max_length=MAX_BLOCKS)] = []
	# Names from the opening table; their variations are included.
	openings: Annotated[list[OpeningName], Field(max_length=MAX_BLOCKS)] = []


class PlayPosition(BaseModel):
	"""A game so far. Sent in full with every request, so the API keeps no state."""

	side: Side
	mode: PlayMode = "training"
	# Chosen by the client once per game. Every random choice follows from it and the moves,
	# so repeating a request repeats its answer.
	seed: Annotated[int, Field(ge=0, le=MAX_SEED)]
	surprise: SurpriseFrequency = "sometimes"
	# The user's list now. It only limits the bot's next move, so it may change during a game;
	# a finished game is sent with the list of the bot's last decision.
	blocked: BlockedReplies = BlockedReplies()
	moves: Annotated[list[UciMove], Field(max_length=MAX_MOVES_PER_REQUEST)]


class PlayMoveRequest(PlayPosition):
	"""The user's new move in the position after `moves`."""

	move: UciMove
	# Play the move although it was judged a mistake (or could not be judged).
	keep: bool = False


class PlayedLine(BaseModel):
	"""The repertoire line a finished game followed."""

	course_id: str
	course_name: str
	line_id: str
	line_name: str


class PlayQuiz(BaseModel):
	"""The choices of the questions written for the line, without the answers."""

	advantages: list[Advantage]
	plans: list[str]


class PlayProgress(BaseModel):
	"""How the game goes on after an accepted move."""

	opponent_reply: MoveOut | None
	finished: bool
	# The latest named opening the game has reached, with the reply; it names nothing to come.
	opening: OpeningRef | None
	# Set when the game finished in the repertoire; None outside it.
	line: PlayedLine | None
	# None when the line has no written questions, and outside the repertoire.
	quiz: PlayQuiz | None


class PlayMoveResponse(BaseModel):
	"""The verdict on the user's move. It is accepted exactly when `progress` is set."""

	result: PlayResult
	# False when a judged move is kept: it was counted when it was first judged.
	counts_as_mistake: bool
	# Whether the position before the move was in the repertoire.
	in_repertoire: bool
	move: MoveOut
	# For a rejected move, what to play instead: the repertoire's moves, or the engine's best.
	expected_moves: list[MoveOut]
	# The name of the position after a move outside the repertoire.
	other_opening: OpeningRef | None
	mistake: MistakeOut | None
	engine: EngineOut | None
	progress: PlayProgress | None


HintSource = Literal["course", "engine"]


class PlayHintRequest(PlayPosition):
	"""Ask for help in the position after `moves`."""

	source: HintSource


class CourseRef(BaseModel):
	"""Points at a course."""

	id: str
	name: str


class HintMove(BaseModel):
	"""A move worth playing here."""

	move: MoveOut
	# Engine hints: how much it is behind the engine's best move.
	loss_cp: int | None
	# Course hints: the courses that play it.
	courses: list[CourseRef]


class PlayHint(BaseModel):
	"""Moves from the user's courses, or the engine's best moves (best first)."""

	source: HintSource
	in_repertoire: bool
	# Empty when no course reaches this position, or when the engine is unavailable.
	moves: list[HintMove]


class PlayGradeRequest(PlayPosition):
	"""The user's answers about a finished game. None: the question was not asked."""

	evaluation: EvaluationBand
	advantages: list[Advantage] | None = None
	# Index into the `plans` of the quiz.
	plan: Annotated[int, Field(ge=0)] | None = None


class EvaluationGrade(BaseModel):
	"""The engine's evaluation from the user's side, and whether the answer fits."""

	correct: bool
	band: EvaluationBand
	score_cp: int
	# Moves to mate: positive when the user mates, negative when the user is mated.
	mate: int | None


class AdvantagesGrade(BaseModel):
	"""What the user has more or better of in the position, sorted by how it was answered."""

	# Every clear advantage was chosen and nothing wrong.
	correct: bool
	found: list[Advantage]
	missed: list[Advantage]
	# Chosen, and open to debate: neither right nor wrong.
	arguable: list[Advantage]
	wrong: list[Advantage]
	why: TextOut


class PlanGrade(BaseModel):
	"""How to go on from the position."""

	correct: bool
	answer: int
	why: TextOut


class PlayGradeResponse(BaseModel):
	"""The graded answers. A part is None when it could not be asked or graded."""

	# None without the engine.
	evaluation: EvaluationGrade | None
	advantages: AdvantagesGrade | None
	plan: PlanGrade | None


# --- the review ----------------------------------------------------------------------------

# theory: in a course or the opening table. good, inaccuracy, mistake: by what the engine says
# it loses, or listed as a mistake. unknown: the engine could not judge it.
ReviewVerdict = Literal["theory", "good", "inaccuracy", "mistake", "unknown"]


class TheoryMove(BaseModel):
	"""A move that courses or the opening table play in a position."""

	move: MoveOut
	courses: list[CourseRef]
	# The opening it belongs to, if the opening table knows the move.
	opening: str | None


class ReviewedMove(BaseModel):
	"""One move against theory and, unless it is the bot's, the engine."""

	ply: int
	move: MoveOut
	by_user: bool
	# None for the bot's moves.
	verdict: ReviewVerdict | None
	# The move as theory, if it is.
	theory: TheoryMove | None
	# Everything theory plays here, the user's courses first.
	theory_moves: list[TheoryMove]
	mistake: MistakeOut | None
	# From the side of the player who moved; None for the bot's moves and without the engine.
	# Theory has a cost too.
	engine: EngineOut | None


SurpriseKind = Literal["trap", "blunder"]


class TrapInfo(BaseModel):
	"""A trap, and how many people fall for it."""

	name: str
	idea: TextOut
	answer_move: MoveOut
	answer: TextOut
	# Measured: the share of `players` who fall for it, in `games` games.
	fall_share: float
	players: str
	games: int
	source_url: str
	retrieved_at: date


class TrapOut(TrapInfo):
	"""The trap the bot set, told after the game."""

	# Whether the user played one of the replies that fall into it.
	fell_for_it: bool


class SurpriseOut(BaseModel):
	"""The bot's trap or blunder."""

	kind: SurpriseKind
	ply: int
	move: MoveOut
	# What the move loses against the engine's best one; None if the engine cannot say.
	loss_cp: int | None
	trap: TrapOut | None


class PlayReview(BaseModel):
	"""Every move of a finished game checked."""

	moves: list[ReviewedMove]
	surprise: SurpriseOut | None
	# The user's moves judged `mistake`.
	mistakes: int
	# 1 = no winning chances lost, 0 = the game thrown away. None if a move is `unknown`.
	score: float | None


# --- rated games ---------------------------------------------------------------------------


class RatedGameRequest(PlayPosition):
	"""A finished rated game."""

	# Where the rating begins; used only for the first rated game of this side.
	start_rating: Annotated[int, Field(ge=100, le=3000)] | None = None


class RatedGameResult(BaseModel):
	"""How the game changed the rating."""

	# False when a move could not be judged: the rating stays as it was.
	rated: bool
	score: float | None
	rating_before: int | None
	rating_after: int | None
	# Rated games of this side, with this one.
	games: int | None


# --- free analysis -------------------------------------------------------------------------


class AnalysisRequest(BaseModel):
	"""Any position, given by the moves that lead to it."""

	# The user's side: only used to prefer that side's course about the opening.
	side: Side
	moves: Annotated[list[UciMove], Field(max_length=MAX_MOVES_PER_REQUEST)]


class MoveCheckRequest(AnalysisRequest):
	"""Any position after at least one move."""

	moves: Annotated[list[UciMove], Field(min_length=1, max_length=MAX_MOVES_PER_REQUEST)]


class CourseNote(BaseModel):
	"""What a course says about the last move."""

	course: CourseRef
	note: TextOut


class PositionTheory(BaseModel):
	"""What the courses of both sides, the opening table and the traps know about a position."""

	# The latest named opening on the way here.
	opening: OpeningRef | None
	# What theory plays next, without the listed mistakes.
	moves: list[TheoryMove]
	notes: list[CourseNote]
	# Set when the last move sets a trap.
	trap: TrapInfo | None


# --- blocked replies -----------------------------------------------------------------------


class BlockRequest(BaseModel):
	"""Block one reply (`moves` and `move`) or an opening (`opening`) when playing `side`."""

	side: Side
	moves: Annotated[list[UciMove], Field(max_length=MAX_MOVES_PER_REQUEST)] = []
	move: UciMove | None = None
	opening: OpeningName | None = None


class BlockOut(BaseModel):
	"""A stored block."""

	id: int
	side: Side
	# Set for a single reply: the moves that led there, the reply, and its position.
	moves: list[MoveOut]
	move: MoveOut | None
	position_key: str | None
	# Set for a whole opening.
	opening: str | None
