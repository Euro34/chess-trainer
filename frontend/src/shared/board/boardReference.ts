import { createContext, useContext } from "react";

import type { BoardReference, MoveSequence } from "./notation";

/**
 * Lets notation in text ("4.d3", "...Bc5") point at the board. A page with a board provides
 * it; without a provider, notation is only shown in bold.
 */
export interface BoardReferenceContextValue {
	/** Known moves, so that "4.d3" finds the move played at move 4. */
	sequences: readonly MoveSequence[];
	/** The position on the board, for moves that are not in any sequence. */
	fen: string;
	show: (reference: BoardReference | null) => void;
}

export const BoardReferenceContext = createContext<BoardReferenceContextValue | null>(null);

export function useBoardReference(): BoardReferenceContextValue | null {
	return useContext(BoardReferenceContext);
}
