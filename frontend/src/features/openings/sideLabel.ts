import type { BoardSide } from "../../shared/board/ChessBoard";

export const SIDE_NAMES: Record<BoardSide, string> = { white: "White", black: "Black" };

/** "White's move 4", "Black's move 4": a ply (1 = White's first move) in words. */
export function plyInWords(ply: number): string {
	const side = ply % 2 === 1 ? "White" : "Black";
	return `${side}'s move ${String(Math.ceil(ply / 2))}`;
}
