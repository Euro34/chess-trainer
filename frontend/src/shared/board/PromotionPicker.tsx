import { defaultPieces } from "react-chessboard";

import type { BoardSide } from "./ChessBoard";

const PIECES = [
	{ piece: "q", name: "Queen" },
	{ piece: "r", name: "Rook" },
	{ piece: "b", name: "Bishop" },
	{ piece: "n", name: "Knight" },
] as const;
const FILES = "abcdefgh";
const SQUARE_PERCENT = 12.5;

interface PromotionPickerProps {
	/** The square the pawn moves to; the choices open there. */
	square: string;
	/** Whose pawn it is. */
	side: BoardSide;
	/** The side at the bottom of the board. */
	orientation: BoardSide;
	onChoose: (piece: string) => void;
	onCancel: () => void;
}

/** The four pieces a pawn can become, on the squares below the promotion square. */
export function PromotionPicker({
	square,
	side,
	orientation,
	onChoose,
	onCancel,
}: PromotionPickerProps) {
	const file = FILES.indexOf(square.charAt(0));
	const column = orientation === "white" ? file : FILES.length - 1 - file;
	return (
		<div
			className="board__promotion"
			role="dialog"
			aria-label="Choose a piece"
			style={{ left: `${String(column * SQUARE_PERCENT)}%` }}
		>
			{PIECES.map(({ piece, name }, index) => {
				const Piece =
					defaultPieces[`${side === "white" ? "w" : "b"}${piece.toUpperCase()}`];
				return (
					<button
						key={piece}
						type="button"
						className="board__promotion-piece"
						aria-label={name}
						title={name}
						autoFocus={index === 0}
						onClick={() => {
							onChoose(piece);
						}}
					>
						{Piece && <Piece />}
					</button>
				);
			})}
			<button type="button" className="board__promotion-cancel" onClick={onCancel}>
				Cancel
			</button>
		</div>
	);
}
