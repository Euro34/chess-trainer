"""HTTP routes of the random opening player."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.errors import ErrorResponse
from app.runtime import Runtime, get_runtime

from .play import OpeningPlayer, PlayRules
from .play_schemas import (
	PlayGradeRequest,
	PlayGradeResponse,
	PlayHint,
	PlayHintRequest,
	PlayMoveRequest,
	PlayMoveResponse,
	PlayPosition,
	PlayProgress,
)

PLAY_ERRORS: dict[int | str, dict[str, object]] = {
	409: {
		"model": ErrorResponse,
		"description": "The moves do not fit a game (wrong turn, finished, or off the repertoire).",
	},
}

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
			surprise_rate=settings.play_surprise_rate,
			surprise_latest_turn=settings.play_surprise_latest_turn,
			surprise_max_loss_cp=settings.play_surprise_max_loss_cp,
			surprise_candidates=settings.play_surprise_candidates,
			followup_moves=settings.play_followup_moves,
			equal_cp=settings.play_equal_cp,
			clear_cp=settings.play_clear_cp,
			band_tolerance_cp=settings.play_band_tolerance_cp,
		),
	)


Player = Annotated[OpeningPlayer, Depends(get_opening_player)]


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
