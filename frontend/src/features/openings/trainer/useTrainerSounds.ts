import { useEffect, useRef } from "react";

import { playSound } from "../../../shared/settings/sound";
import type { TrainerState } from "./trainerState";

/** A soft sound for each move, a mistake and a finished line, when sound is switched on. */
export function useTrainerSounds(state: TrainerState, enabled: boolean): void {
	const moveCount = state.moves.length + (state.pendingMove ? 1 : 0);
	const previousMoves = useRef(moveCount);
	const mistakeShown = state.status === "feedback" && state.feedback?.counts_as_mistake === true;
	const complete = state.status === "complete";

	useEffect(() => {
		if (enabled && moveCount > previousMoves.current) {
			playSound("move");
		}
		previousMoves.current = moveCount;
	}, [moveCount, enabled]);

	useEffect(() => {
		if (enabled && mistakeShown) {
			playSound("mistake");
		}
	}, [mistakeShown, enabled]);

	useEffect(() => {
		if (enabled && complete) {
			playSound("complete");
		}
	}, [complete, enabled]);
}
