import { useEffect, useState } from "react";

import { findMove, needsPromotion } from "./chess";

export interface Premove {
	from: string;
	to: string;
}

/** Long enough to see the opponent's move before the premove answers it. */
const PREMOVE_DELAY_MS = 150;

interface PremoveOptions {
	fen: string;
	canMove: boolean;
	canPremove: boolean;
	onMove: (uci: string) => void;
}

/**
 * A move chosen while the opponent is still thinking. It is played as soon as it is the user's
 * turn if it is legal then, and dropped otherwise. A pawn that promotes becomes a queen.
 */
export function usePremove({ fen, canMove, canPremove, onMove }: PremoveOptions) {
	const [premove, setPremove] = useState<Premove | null>(null);
	// The game stopped, e.g. to explain a mistake: the premove was meant for another position.
	if (premove && !canMove && !canPremove) {
		setPremove(null);
	}

	useEffect(() => {
		if (!premove || !canMove) {
			return;
		}
		const timer = setTimeout(() => {
			setPremove(null);
			const { from, to } = premove;
			const move = findMove(fen, from, to, needsPromotion(fen, from, to) ? "q" : undefined);
			if (move) {
				onMove(move.lan);
			}
		}, PREMOVE_DELAY_MS);
		return () => {
			clearTimeout(timer);
		};
	}, [premove, canMove, fen, onMove]);

	return [premove, setPremove] as const;
}
