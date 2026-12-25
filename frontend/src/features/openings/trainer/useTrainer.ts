import { useCallback, useEffect, useReducer, useRef } from "react";

import { ApiError } from "../../../shared/api/client";
import { replayUci, sanOfUci } from "../../../shared/board/chess";
import { judgeMove, type LineDetail, requestOpponentMove } from "../api";
import type { TrainingMode } from "../trainingMode";
import { boardMoves, initialTrainerState, type TrainerState, trainerReducer } from "./trainerState";

/** A short pause before the opponent's move, so it can be followed on the board. */
export const OPPONENT_DELAY_MS = 450;

function opponentStarts(line: LineDetail): boolean {
	// White moves first, so the opponent starts whenever the user plays Black.
	return line.side === "black";
}

function errorMessage(error: unknown): string {
	return error instanceof ApiError ? error.message : "Something went wrong.";
}

export interface Trainer {
	state: TrainerState;
	/** The position currently on the board, as FEN. */
	fen: string;
	play: (uci: string) => void;
	takeBack: () => void;
	continueThere: () => void;
	showPreview: () => void;
	hint: () => void;
	/** The user looks at the analysis, which gives the answer away. */
	analysed: () => void;
	restart: () => void;
}

/** Runs one training attempt: talks to the judge, plays the opponent, tracks the result. */
export function useTrainer(courseId: string, mode: TrainingMode, line: LineDetail): Trainer {
	const [state, dispatch] = useReducer(trainerReducer, undefined, () =>
		initialTrainerState(line.id, opponentStarts(line)),
	);
	// Answers to an earlier attempt (before a restart) must not change the current one.
	const attempt = useRef(0);
	const fen = replayUci(boardMoves(state)).fen();

	useEffect(() => {
		if (state.status !== "starting") {
			return;
		}
		const current = attempt.current;
		requestOpponentMove({ course_id: courseId, line_id: state.lineId, mode, moves: [] }).then(
			(progress) => {
				if (attempt.current === current) {
					dispatch({ type: "opponent-move-ready", progress });
				}
			},
			(error: unknown) => {
				if (attempt.current === current) {
					dispatch({ type: "failed", message: errorMessage(error) });
				}
			},
		);
	}, [state.status, state.lineId, courseId, mode]);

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

	const play = useCallback(
		(uci: string) => {
			if (state.status !== "your-turn") {
				return;
			}
			const san = sanOfUci(fen, uci);
			if (!san) {
				return;
			}
			const current = attempt.current;
			dispatch({ type: "submit", move: { uci, san } });
			judgeMove({
				course_id: courseId,
				line_id: state.lineId,
				mode,
				moves: state.moves.map((move) => move.uci),
				move: uci,
			}).then(
				(response) => {
					if (attempt.current === current) {
						dispatch({ type: "judged", response });
					}
				},
				(error: unknown) => {
					if (attempt.current === current) {
						dispatch({ type: "failed", message: errorMessage(error) });
					}
				},
			);
		},
		[state.status, state.lineId, state.moves, fen, courseId, mode],
	);

	// Replays the line being trained now, which may be a side line the user continued into.
	// Mixed practice starts over from the beginning, where every line is still possible.
	const restart = useCallback(() => {
		attempt.current += 1;
		const lineId = mode === "mixed" ? line.id : state.lineId;
		dispatch({ type: "restart", lineId, opponentStarts: opponentStarts(line) });
	}, [line, mode, state.lineId]);

	return {
		state,
		fen,
		play,
		takeBack: () => {
			dispatch({ type: "take-back" });
		},
		continueThere: () => {
			dispatch({ type: "continue-there" });
		},
		showPreview: () => {
			dispatch({ type: "show-preview" });
		},
		hint: () => {
			dispatch({ type: "hint" });
		},
		analysed: () => {
			dispatch({ type: "analysed" });
		},
		restart,
	};
}
