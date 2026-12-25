import { useCallback, useEffect, useRef } from "react";

import { moveSound, playSound } from "../../../shared/settings/sound";
import type { MoveOut } from "../api";

/** What the sounds depend on; both the trainer's and the random player's state have it. */
interface SoundCues {
	moves: readonly MoveOut[];
	pendingMove: MoveOut | null;
	status: string;
	feedback: { counts_as_mistake: boolean } | null;
}

/**
 * A sound for each move, a mistake and a finished line, when sound is switched on. Returns a
 * function for the sound of a premove, which the board reports itself.
 */
export function useTrainerSounds(state: SoundCues, enabled: boolean): () => void {
	const latest = state.pendingMove ?? state.moves.at(-1);
	const moveCount = state.moves.length + (state.pendingMove ? 1 : 0);
	const previousCount = useRef(moveCount);
	const mistakeShown = state.status === "feedback" && state.feedback?.counts_as_mistake === true;
	const complete = state.status === "complete";

	useEffect(() => {
		if (enabled && latest && moveCount > previousCount.current) {
			playSound(moveSound(latest.san));
		}
		previousCount.current = moveCount;
	}, [moveCount, latest, enabled]);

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

	return useCallback(() => {
		if (enabled) {
			playSound("premove");
		}
	}, [enabled]);
}
