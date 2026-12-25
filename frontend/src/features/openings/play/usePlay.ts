import { useCallback, useEffect, useReducer, useState } from "react";

import { ApiError } from "../../../shared/api/client";
import { replayUci, sanOfUci } from "../../../shared/board/chess";
import {
	judgePlayMove,
	type PlayHintRequest,
	requestPlayHint,
	requestPlayOpponentMove,
} from "../api";
import { OPPONENT_DELAY_MS } from "../trainer/useTrainer";
import type { Game } from "./playSetup";
import { initialPlayState, type PlayAction, playReducer, shownMoves } from "./playState";

function failure(error: unknown): PlayAction {
	const message = error instanceof ApiError ? error.message : "Something went wrong.";
	return { type: "failed", message };
}

/** Runs one game. A new game is a new component (its key is the seed), so nothing leaks over. */
export function usePlay({ side, seed, surprise }: Game) {
	const [state, dispatch] = useReducer(playReducer, side === "white", initialPlayState);
	const fen = replayUci(shownMoves(state).map((move) => move.uci)).fen();

	useEffect(() => {
		if (state.status !== "starting") {
			return;
		}
		let current = true;
		requestPlayOpponentMove({ side, seed, surprise, moves: [] }).then(
			(progress) => {
				if (current) {
					dispatch({ type: "opponent-move-ready", progress });
				}
			},
			(error: unknown) => {
				if (current) {
					dispatch(failure(error));
				}
			},
		);
		return () => {
			current = false;
		};
	}, [state.status, side, seed, surprise]);

	useEffect(() => {
		if (state.status !== "opponent") {
			return;
		}
		const timer = setTimeout(() => {
			dispatch({ type: "opponent-moved" });
		}, OPPONENT_DELAY_MS);
		return () => {
			clearTimeout(timer);
		};
	}, [state.status]);

	const judge = useCallback(
		(uci: string, kept: boolean) => {
			const moves = state.moves.map((move) => move.uci);
			judgePlayMove({ side, seed, surprise, moves, move: uci, keep: kept }).then(
				(response) => {
					dispatch({ type: "judged", response, kept });
				},
				(error: unknown) => {
					dispatch(failure(error));
				},
			);
		},
		[state.moves, side, seed, surprise],
	);

	const play = useCallback(
		(uci: string) => {
			const san = state.status === "your-turn" ? sanOfUci(fen, uci) : null;
			if (!san) {
				return;
			}
			dispatch({ type: "submit", move: { uci, san } });
			judge(uci, false);
		},
		[state.status, fen, judge],
	);

	/** Play the judged move although it is not in the repertoire or not the best. */
	const keepMove = () => {
		if (state.status === "feedback" && state.pendingMove) {
			dispatch({ type: "keep" });
			judge(state.pendingMove.uci, true);
		}
	};

	const [hintStatus, setHintStatus] = useState<"idle" | "loading" | "error">("idle");
	const askHint = (source: PlayHintRequest["source"]) => {
		const moves = state.moves.map((move) => move.uci);
		setHintStatus("loading");
		requestPlayHint({ side, seed, surprise, moves, source }).then(
			(hint) => {
				setHintStatus("idle");
				dispatch({ type: "hinted", hint, ply: moves.length });
			},
			() => {
				setHintStatus("error");
			},
		);
	};

	return { state, fen, play, keepMove, askHint, hintStatus, dispatch };
}
