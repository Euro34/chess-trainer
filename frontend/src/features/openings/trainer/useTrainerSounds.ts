import { useEffect, useRef } from "react";

import { playSound } from "../../../shared/settings/sound";

/** What the sounds depend on; both the trainer's and the random player's state have it. */
interface SoundCues {
	moves: readonly unknown[];
	pendingMove: object | null;
	status: string;
	feedback: { counts_as_mistake: boolean } | null;
}

/** A soft sound for each move, a mistake and a finished line, when sound is switched on. */
export function useTrainerSounds(state: SoundCues, enabled: boolean): void {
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
