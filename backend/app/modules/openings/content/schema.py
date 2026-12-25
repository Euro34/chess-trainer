"""The shape of content files. Chess and cross-file rules live in validator.py."""

from datetime import date
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, model_validator

SCHEMA_VERSION = 1

Slug = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")]
EcoCode = Annotated[str, StringConstraints(pattern=r"^[A-E][0-9]{2}$")]
NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
San = Annotated[str, StringConstraints(pattern=r"^\S+$")]
Ply = Annotated[int, Field(ge=1)]


class ContentModel(BaseModel):
	"""Base for content models: unknown keys are errors, so typos never pass silently."""

	model_config = ConfigDict(extra="forbid", frozen=True)


class AiProvenance(ContentModel):
	"""Written by AI to fill a gap. Never attached to a source."""

	origin: Literal["ai"]


class SourcedProvenance(ContentModel):
	"""Paraphrased from a source page that supports the whole claim."""

	origin: Literal["sourced"]
	source_id: Slug
	url: HttpUrl
	retrieved_at: date


Provenance = Annotated[AiProvenance | SourcedProvenance, Field(discriminator="origin")]


class ExplainedText(ContentModel):
	"""Text shown to the user, always with where it came from."""

	text: NonEmptyText
	provenance: Provenance


class MoveSource(ContentModel):
	"""A source for the line's moves up to and including `up_to_ply`."""

	id: Slug
	locator: NonEmptyText
	up_to_ply: Ply


class Note(ContentModel):
	"""Shown when the move at `ply` is played."""

	ply: Ply
	text: NonEmptyText
	provenance: Provenance


class ListedMistake(ContentModel):
	"""A wrong move with what is wrong about it and the moves that punish it."""

	move: San
	title: NonEmptyText
	reason: NonEmptyText
	refutation: list[San] = []
	provenance: Provenance


class Mistake(ListedMistake):
	"""A wrong move the trained side might play instead of the line's move at `ply`."""

	ply: Ply


# What one side can have more or better of. The random opening player offers all as answers.
# "none" means that the trained side has no clear advantage: many sound openings end level.
Advantage = Literal[
	"king-safety",
	"pawn-structure",
	"piece-activity",
	"space",
	"development",
	"centre-control",
	"material",
	"none",
]


class AdvantagesQuestion(ContentModel):
	"""What the trained side has more or better of where the line ends."""

	# Every clear advantage; a full answer names all of them.
	correct: Annotated[list[Advantage], Field(min_length=1)]
	# A case can be made for these, so choosing or leaving them out is never wrong.
	arguable: list[Advantage] = []
	why: ExplainedText


class PlanQuestion(ContentModel):
	"""How the trained side should go on: one right plan and two or three wrong ones."""

	correct: NonEmptyText
	wrong: Annotated[list[NonEmptyText], Field(min_length=2, max_length=3)]
	why: ExplainedText


class LineQuiz(ContentModel):
	"""Questions the random opening player asks where the line ends."""

	advantages: AdvantagesQuestion
	plan: PlanQuestion


class LineSummary(ContentModel):
	"""The explanation shown when a line is finished."""

	why_good: ExplainedText
	main_idea: ExplainedText
	plans: ExplainedText | None = None


class LineFile(ContentModel):
	"""One line of a course: the unit people write."""

	schema_version: Literal[1]
	id: Slug
	course_id: Slug
	name: NonEmptyText
	kind: Literal["main", "side"]
	parent_line_id: Slug | None = None
	moves: Annotated[list[San], Field(min_length=1)]
	move_sources: Annotated[list[MoveSource], Field(min_length=1)]
	notes: list[Note] = []
	mistakes: list[Mistake] = []
	summary: LineSummary
	# Every line needs one, unless it ends the game (checked by the validator).
	quiz: LineQuiz | None = None

	@model_validator(mode="after")
	def _parent_matches_kind(self) -> Self:
		if self.kind == "main" and self.parent_line_id is not None:
			raise ValueError("a main line has no parent_line_id")
		if self.kind == "side" and self.parent_line_id is None:
			raise ValueError("a side line needs parent_line_id")
		return self


class CourseFile(ContentModel):
	"""course.yaml: one course, i.e. one opening from one side's point of view."""

	schema_version: Literal[1]
	id: Slug
	name: NonEmptyText
	side: Literal["white", "black"]
	eco_codes: Annotated[list[EcoCode], Field(min_length=1)]
	summary: ExplainedText
	main_line_id: Slug
	line_order: Annotated[list[Slug], Field(min_length=1)]
	# Every course needs a trap. If beginners' games show none, this says what was searched.
	no_trap_reason: NonEmptyText | None = None


class TrapMistake(ListedMistake):
	"""A reply that falls into the trap, and how many players choose it."""

	# Measured in the games described by the trap's `popularity`, 0 to 1.
	share: Annotated[float, Field(gt=0, le=1)]


class TrapAnswer(ExplainedText):
	"""A good reply to the trap and why it works."""

	move: San


class TrapPopularity(ContentModel):
	"""Where the measured shares come from."""

	source_id: Slug
	url: HttpUrl
	retrieved_at: date
	# Which players, e.g. "rated below 1200 on Lichess".
	players: NonEmptyText
	# Games that reached the trap.
	games: Annotated[int, Field(gt=0)]


class TrapFile(ContentModel):
	"""traps/<id>.yaml: a trap the random opening player may set."""

	schema_version: Literal[1]
	id: Slug
	name: NonEmptyText
	# The user's side: who has to see through it.
	against: Literal["white", "black"]
	# From the starting position; the last move sets the trap.
	moves: Annotated[list[San], Field(min_length=1)]
	move_sources: Annotated[list[MoveSource], Field(min_length=1)]
	idea: ExplainedText
	mistakes: Annotated[list[TrapMistake], Field(min_length=1)]
	answer: TrapAnswer
	popularity: TrapPopularity

	@property
	def fall_share(self) -> float:
		"""The share of players who fall into the trap."""
		return sum(mistake.share for mistake in self.mistakes)


# "engine-best-move": the move is the engine's choice, not theory. The validator limits it to
# the trained side's final move, and the content engine check confirms it is the best move.
# "explorer-line": the moves themselves; real games were played that way (traps only).
LocatorFormat = Literal[
	"lichess-openings-name", "wikibooks-page-title", "engine-best-move", "explorer-line", "none"
]
SourceUse = Literal["moves", "explanations", "popularity", "trap-moves"]


class SourceEntry(ContentModel):
	"""One source in the registry, with its licence as checked on its own site."""

	id: Slug
	name: NonEmptyText
	url: HttpUrl
	license: NonEmptyText
	license_url: HttpUrl
	checked_at: date
	used_for: Annotated[list[SourceUse], Field(min_length=1)]
	# How a move_sources locator names a place in this source; "none" if not a move source.
	locator_format: LocatorFormat
	# Sourced texts must link inside one of these prefixes.
	url_prefixes: Annotated[list[NonEmptyText], Field(min_length=1)]


class SourceRegistryFile(ContentModel):
	"""content/sources/sources.yaml."""

	schema_version: Literal[1]
	sources: Annotated[list[SourceEntry], Field(min_length=1)]
