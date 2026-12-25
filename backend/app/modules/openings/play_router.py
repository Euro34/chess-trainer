"""HTTP routes of the random opening player."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.errors import AppError, ErrorResponse
from app.core.ratings import RatingBook
from app.runtime import Runtime, get_rating_book, get_runtime, get_session

from .blocks import BlockList, BlockRepository
from .play import OpeningPlayer
from .play_game import PlayRules
from .play_schemas import (
	MAX_NAME_LENGTH,
	BlockOut,
	BlockRequest,
	PlayGradeRequest,
	PlayGradeResponse,
	PlayHint,
	PlayHintRequest,
	PlayMoveRequest,
	PlayMoveResponse,
	PlayPosition,
	PlayProgress,
	PlayReview,
	RatedGameRequest,
	RatedGameResult,
)
from .verdicts import HTTP_CONFLICT

PLAY_ERRORS: dict[int | str, dict[str, object]] = {
	409: {
		"model": ErrorResponse,
		"description": "The moves do not fit a game (wrong turn, finished, or off the repertoire).",
	},
}

NOT_FOUND: dict[int | str, dict[str, object]] = {
	404: {"model": ErrorResponse, "description": "There is no such block."},
}
# What the ratings of the random opening player are filed under, one per side.
RATED_ITEM_TYPE = "random_opening"
HTTP_NO_CONTENT = 204

router = APIRouter(prefix="/openings/play", tags=["openings"])


def get_opening_player(runtime: Annotated[Runtime, Depends(get_runtime)]) -> OpeningPlayer:
	"""Build the player from the shared runtime (cheap: it only wraps shared objects)."""
	settings = runtime.settings
	analyzer = runtime.analyzer
	probed = runtime.engine_info.name if runtime.engine_info else None
	return OpeningPlayer(
		runtime.content.catalog,
		analyzer,
		lambda: (analyzer.name if analyzer else None) or probed,
		PlayRules(
			playable_loss_cp=settings.judge_playable_loss_cp,
			inaccuracy_loss_cp=settings.play_inaccuracy_loss_cp,
			surprise_latest_turn=settings.play_surprise_latest_turn,
			trap_share=settings.play_trap_share,
			blunder_min_loss_cp=settings.play_blunder_min_loss_cp,
			blunder_max_loss_cp=settings.play_blunder_max_loss_cp,
			engine_candidates=settings.play_engine_candidates,
			followup_moves=settings.play_followup_moves,
			equal_cp=settings.play_equal_cp,
			clear_cp=settings.play_clear_cp,
			band_tolerance_cp=settings.play_band_tolerance_cp,
			zero_score_loss=settings.play_zero_score_loss,
		),
	)


def get_block_list(
	runtime: Annotated[Runtime, Depends(get_runtime)],
	session: Annotated[Session, Depends(get_session)],
) -> BlockList:
	"""The blocked replies, bound to this request's database session."""
	return BlockList(BlockRepository(session), runtime.content.catalog)


Player = Annotated[OpeningPlayer, Depends(get_opening_player)]
Blocks = Annotated[BlockList, Depends(get_block_list)]


# Plain `def` (not async): each may wait for the engine, so FastAPI runs them in a thread.
@router.post("/opponent-move", responses=PLAY_ERRORS)
def play_opponent_move(request: PlayPosition, player: Player) -> PlayProgress:
	"""The bot's move, e.g. White's first move when the user plays Black."""
	return player.opponent_move(request)


@router.post("/judge-move", responses=PLAY_ERRORS)
def play_judge_move(request: PlayMoveRequest, player: Player) -> PlayMoveResponse:
	"""Judge the user's move over the whole repertoire and play the bot's reply."""
	return player.judge(request)


@router.post("/hint", responses=PLAY_ERRORS)
def play_hint(request: PlayHintRequest, player: Player) -> PlayHint:
	"""Moves to play here, from the user's courses or from the engine."""
	return player.hint(request)


@router.post("/grade", responses=PLAY_ERRORS)
def play_grade(request: PlayGradeRequest, player: Player) -> PlayGradeResponse:
	"""Grade the user's answers about the final position."""
	return player.grade(request)


@router.post("/review", responses=PLAY_ERRORS)
def play_review(request: PlayPosition, player: Player) -> PlayReview:
	"""Check every move of a finished game against theory and the engine."""
	return player.review(request)


@router.post("/rated-games", responses=PLAY_ERRORS)
def play_rated_game(
	request: RatedGameRequest,
	player: Player,
	ratings: Annotated[RatingBook, Depends(get_rating_book)],
) -> RatedGameResult:
	"""Score a finished rated game and change the rating of its side. A repeat counts once."""
	if request.mode != "rated":
		raise AppError(HTTP_CONFLICT, "not_rated", "Only rated games change the rating.")
	score = player.review(request).score
	if score is None:
		return RatedGameResult(
			rated=False, score=None, rating_before=None, rating_after=None, games=None
		)
	change = ratings.record(
		RATED_ITEM_TYPE, request.side, str(request.seed), score, request.start_rating
	)
	return RatedGameResult(
		rated=True,
		score=score,
		rating_before=change.before,
		rating_after=change.after,
		games=change.games,
	)


@router.get("/blocks")
def list_blocks(blocks: Blocks) -> list[BlockOut]:
	"""Every reply and opening the bot must not play, for both sides."""
	return blocks.blocks()


@router.post("/blocks", responses=PLAY_ERRORS)
def add_block(request: BlockRequest, blocks: Blocks) -> BlockOut:
	"""Stop the bot from playing a reply in a position, or a whole opening."""
	return blocks.add(request)


@router.delete("/blocks/{block_id}", status_code=HTTP_NO_CONTENT, responses=NOT_FOUND)
def remove_block(block_id: int, blocks: Blocks) -> Response:
	"""Allow a reply or an opening again."""
	blocks.remove(block_id)
	return Response(status_code=HTTP_NO_CONTENT)


@router.get("/opening-names")
def search_opening_names(
	blocks: Blocks, q: Annotated[str, Query(min_length=2, max_length=MAX_NAME_LENGTH)]
) -> list[str]:
	"""Names in the opening table that contain every word of `q`, general names first."""
	return blocks.search_openings(q)
