import { type CSSProperties, useState } from "react";
import { Chessboard } from "react-chessboard";

import { findMove, legalMovesFrom, needsPromotion } from "./chess";

export type BoardSide = "white" | "black";

export interface BoardArrow {
	from: string;
	to: string;
	kind: "expected" | "hint" | "reply" | "reference";
}

/** Why a square is marked: the last move, a hint, or a move named in the text. */
export type BoardMark = "last-move" | "hint" | "reference";

interface ChessBoardProps {
	fen: string;
	orientation: BoardSide;
	/** False while the app is thinking or showing feedback: pieces cannot be moved. */
	canMove: boolean;
	/** Called with a legal move in UCI, e.g. "g1f3" or "e7e8q". */
	onMove: (uci: string) => void;
	arrows?: readonly BoardArrow[];
	/** Squares to mark, e.g. the last move or a hint, by kind. */
	marks?: Readonly<Record<string, BoardMark>>;
	/** A short description for screen readers, e.g. whose move it is and the last move. */
	label: string;
	/** How long pieces take to move; 0 switches animation off. */
	animationMs?: number;
}

const DEFAULT_ANIMATION_MS = 250;

const PROMOTION_PIECES = [
	{ piece: "q", name: "Queen" },
	{ piece: "r", name: "Rook" },
	{ piece: "b", name: "Bishop" },
	{ piece: "n", name: "Knight" },
] as const;

const ARROW_COLORS: Record<BoardArrow["kind"], string> = {
	expected: "rgb(27 122 88 / 85%)",
	hint: "rgb(27 122 88 / 85%)",
	reply: "rgb(160 38 38 / 80%)",
	reference: "rgb(40 110 220 / 80%)",
};

const MARK_STYLES: Record<BoardMark, CSSProperties> = {
	"last-move": { backgroundColor: "rgb(240 200 90 / 45%)" },
	hint: { boxShadow: "inset 0 0 0 4px rgb(27 122 88 / 95%)" },
	reference: {
		backgroundColor: "rgb(40 110 220 / 30%)",
		boxShadow: "inset 0 0 0 4px rgb(40 110 220 / 90%)",
	},
};
const SELECTED_STYLE: CSSProperties = { boxShadow: "inset 0 0 0 4px rgb(240 180 40 / 95%)" };
const TARGET_STYLE: CSSProperties = {
	backgroundImage: "radial-gradient(circle, rgb(20 22 25 / 35%) 22%, transparent 24%)",
};

/** The shared board: drag or click to move. Legality comes from chess.js; judging does not. */
export function ChessBoard({
	fen,
	orientation,
	canMove,
	onMove,
	arrows = [],
	marks = {},
	label,
	animationMs = DEFAULT_ANIMATION_MS,
}: ChessBoardProps) {
	const [selected, setSelected] = useState<string | null>(null);
	const [promotion, setPromotion] = useState<{ from: string; to: string } | null>(null);
	// A selection belongs to one position; forget it when the position changes.
	const [selectionFen, setSelectionFen] = useState(fen);
	if (selectionFen !== fen) {
		setSelectionFen(fen);
		setSelected(null);
		setPromotion(null);
	}

	function tryMove(from: string, to: string): boolean {
		if (!canMove) {
			return false;
		}
		if (needsPromotion(fen, from, to)) {
			setPromotion({ from, to });
			return false;
		}
		const move = findMove(fen, from, to);
		if (!move) {
			return false;
		}
		setSelected(null);
		onMove(move.lan);
		return true;
	}

	function handleSquareClick(square: string) {
		if (!canMove) {
			return;
		}
		if (selected && selected !== square && tryMove(selected, square)) {
			return;
		}
		const hasMoves = legalMovesFrom(fen, square).length > 0;
		setSelected(hasMoves && selected !== square ? square : null);
	}

	function choosePromotion(piece: string) {
		if (promotion) {
			onMove(`${promotion.from}${promotion.to}${piece}`);
		}
		setPromotion(null);
		setSelected(null);
	}

	const squareStyles: Record<string, CSSProperties> = {};
	for (const [square, kind] of Object.entries(marks)) {
		squareStyles[square] = MARK_STYLES[kind];
	}
	if (selected) {
		squareStyles[selected] = { ...squareStyles[selected], ...SELECTED_STYLE };
		for (const move of legalMovesFrom(fen, selected)) {
			squareStyles[move.to] = { ...squareStyles[move.to], ...TARGET_STYLE };
		}
	}

	return (
		<div className="board" role="group" aria-label={label}>
			<Chessboard
				options={{
					position: fen,
					boardOrientation: orientation,
					allowDragging: canMove,
					allowDrawingArrows: false,
					showAnimations: animationMs > 0,
					animationDurationInMs: animationMs,
					arrows: arrows.map((arrow) => ({
						startSquare: arrow.from,
						endSquare: arrow.to,
						color: ARROW_COLORS[arrow.kind],
					})),
					squareStyles,
					lightSquareStyle: { backgroundColor: "var(--board-light)" },
					darkSquareStyle: { backgroundColor: "var(--board-dark)" },
					onPieceDrop: ({ sourceSquare, targetSquare }) =>
						targetSquare ? tryMove(sourceSquare, targetSquare) : false,
					onSquareClick: ({ square }) => {
						handleSquareClick(square);
					},
				}}
			/>
			{promotion && (
				<div className="board__promotion" role="dialog" aria-label="Choose a piece">
					{PROMOTION_PIECES.map(({ piece, name }) => (
						<button
							key={piece}
							type="button"
							className="button"
							onClick={() => {
								choosePromotion(piece);
							}}
						>
							{name}
						</button>
					))}
					<button
						type="button"
						className="button button--quiet"
						onClick={() => {
							setPromotion(null);
						}}
					>
						Cancel
					</button>
				</div>
			)}
		</div>
	);
}
