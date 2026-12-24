"""Request and response models of the random opening player."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field

from .content.schema import KeyFactor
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

PlayResult = Literal[
	# Accepted: a repertoire move, or a sound answer to the bot's surprise.
	"book",
	"good_reply",
	# To be taken back.
	"known_mistake",
	"other_opening",
	"playable",
	"engine_mistake",
	# The engine could not judge it. After a surprise the move is accepted and the game ends.
	"unknown",
]
EvaluationBand = Literal[
	"clearly_worse", "slightly_worse", "equal", "slightly_better", "clearly_better"
]


class PlayPosition(BaseModel):
	"""A game so far. Sent in full with every request, so the API keeps no state."""

	side: Side
	# Chosen by the client once per game. Every random choice follows from it and the moves,
	# so repeating a request repeats its answer.
	seed: Annotated[int, Field(ge=0, le=MAX_SEED)]
	moves: Annotated[list[UciMove], Field(max_length=MAX_MOVES_PER_REQUEST)]


class PlayMoveRequest(PlayPosition):
	"""The user's new move in the position after `moves`."""

	move: UciMove


class PlayedLine(BaseModel):
	"""The repertoire line a finished game followed."""

	course_id: str
	course_name: str
	line_id: str
	line_name: str


class PlayQuiz(BaseModel):
	"""The choices of the questions written for the line, without the answers."""

	factors: list[KeyFactor]
	plans: list[str]


class PlayProgress(BaseModel):
	"""How the game goes on after an accepted move."""

	opponent_reply: MoveOut | None
	finished: bool
	# Set when the game finished in the repertoire; None after a surprise.
	line: PlayedLine | None
	# None when the line has no written questions, and after a surprise.
	quiz: PlayQuiz | None


class SurpriseOut(BaseModel):
	"""The bot's move outside the repertoire. The engine chose it; no source is claimed."""

	ply: int
	move: MoveOut
	# What the move loses against the engine's best one; None if the engine cannot say.
	loss_cp: int | None


class PlayMoveResponse(BaseModel):
	"""The verdict on the user's move. It is accepted exactly when `progress` is set."""

	result: PlayResult
	counts_as_mistake: bool
	move: MoveOut
	# Moves that would have been accepted. Empty when the move was accepted.
	expected_moves: list[MoveOut]
	other_opening: OpeningRef | None
	mistake: MistakeOut | None
	engine: EngineOut | None
	# Told only once the user has answered it, so the opponent's reply never gives it away.
	surprise: SurpriseOut | None
	progress: PlayProgress | None


class PlayGradeRequest(PlayPosition):
	"""The user's answers about a finished game. None: the question was not asked."""

	evaluation: EvaluationBand
	factor: KeyFactor | None = None
	# Index into the `plans` of the quiz.
	plan: Annotated[int, Field(ge=0)] | None = None


class EvaluationGrade(BaseModel):
	"""The engine's evaluation from the user's side, and whether the answer fits."""

	correct: bool
	band: EvaluationBand
	score_cp: int
	# Moves to mate: positive when the user mates, negative when the user is mated.
	mate: int | None


class FactorGrade(BaseModel):
	"""What matters most in the position."""

	correct: bool
	answers: list[KeyFactor]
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
	factor: FactorGrade | None
	plan: PlanGrade | None
