import { type CSSProperties, useEffect, useRef, useState } from "react";
import { Chessboard, defaultArrowOptions } from "react-chessboard";

import {
	checkedKing,
	findMove,
	legalMovesFrom,
	needsPromotion,
	pieceColor,
	premoveTargets,
	withPieceMoved,
} from "./chess";
import { PromotionPicker } from "./PromotionPicker";
import { type Premove, usePremove } from "./usePremove";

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
	/** The side at the bottom. */
	orientation: BoardSide;
	/** The side whose pieces the user moves, normally the one at the bottom. */
	playing?: BoardSide;
	/** False while the app is thinking or showing feedback: pieces cannot be moved. */
	canMove: boolean;
	/** Called with a legal move in UCI, e.g. "g1f3" or "e7e8q". */
	onMove: (uci: string) => void;
	/** True while the opponent is to move: the user's next move can be prepared. */
	canPremove?: boolean;
	onPremoveSet?: () => void;
	/** Lets the user mark squares and draw arrows with the right mouse button. */
	allowDrawing?: boolean;
	arrows?: readonly BoardArrow[];
	/** Squares to mark, e.g. the last move or a hint, by kind. */
	marks?: Readonly<Record<string, BoardMark>>;
	/** A short description for screen readers, e.g. whose move it is and the last move. */
	label: string;
	/** How long pieces take to move; 0 switches animation off. */
	animationMs?: number;
}

const DEFAULT_ANIMATION_MS = 250;
/** A click with a slightly moving hand stays a click. */
const DRAG_DISTANCE_PX = 4;
/** `MouseEvent.button` for the right mouse button. */
const RIGHT_BUTTON = 2;

const ARROW_COLORS: Record<BoardArrow["kind"], string> = {
	expected: "rgb(27 122 88 / 85%)",
	hint: "rgb(27 122 88 / 85%)",
	reply: "rgb(160 38 38 / 80%)",
	reference: "rgb(40 110 220 / 80%)",
};
const DRAWING_COLOR = "#d9622b";
const DRAWING_OPTIONS = {
	...defaultArrowOptions,
	color: DRAWING_COLOR,
	colors: { ...defaultArrowOptions.colors, default: DRAWING_COLOR },
};

const MARK_STYLES: Record<BoardMark, CSSProperties> = {
	"last-move": { backgroundColor: "rgb(240 200 90 / 45%)" },
	hint: { boxShadow: "inset 0 0 0 4px rgb(27 122 88 / 95%)" },
	reference: {
		backgroundColor: "rgb(40 110 220 / 30%)",
		boxShadow: "inset 0 0 0 4px rgb(40 110 220 / 90%)",
	},
};
const DRAWN_STYLE: CSSProperties = { backgroundColor: "rgb(217 98 43 / 60%)" };
const SELECTED_STYLE: CSSProperties = { backgroundColor: "rgb(240 180 40 / 70%)" };
const PREMOVE_STYLE: CSSProperties = { backgroundColor: "rgb(96 84 190 / 60%)" };
const CHECK_STYLE: CSSProperties = {
	backgroundImage: "radial-gradient(circle, rgb(214 40 40 / 95%) 15%, transparent 72%)",
};
/** A dot on an empty square, a ring around a piece that can be captured. */
const TARGET_STYLE: CSSProperties = {
	backgroundImage: "radial-gradient(circle, rgb(20 22 25 / 32%) 20%, transparent 22%)",
};
const CAPTURE_STYLE: CSSProperties = {
	backgroundImage:
		"radial-gradient(circle closest-side, transparent 80%, rgb(20 22 25 / 32%) 82%, rgb(20 22 25 / 32%) 98%, transparent)",
};
const DROP_STYLE: CSSProperties = { boxShadow: "inset 0 0 0 4px rgb(255 255 255 / 80%)" };
const DRAGGED_STYLE: CSSProperties = {
	transform: "scale(1.12)",
	filter: "drop-shadow(0 5px 6px rgb(0 0 0 / 35%))",
};
const DRAG_GHOST_STYLE: CSSProperties = { opacity: 0.35 };

/**
 * The shared board. Moves are made by drag or by click; while the opponent is to move, the same
 * gestures prepare a premove. Legality comes from chess.js; judging does not.
 */
export function ChessBoard({
	fen,
	orientation,
	playing = orientation,
	canMove,
	onMove,
	canPremove = false,
	onPremoveSet,
	allowDrawing = false,
	arrows = [],
	marks = {},
	label,
	animationMs = DEFAULT_ANIMATION_MS,
}: ChessBoardProps) {
	const [selected, setSelected] = useState<string | null>(null);
	const [dragged, setDragged] = useState<string | null>(null);
	const [promotion, setPromotion] = useState<Premove | null>(null);
	const [drawn, setDrawn] = useState<readonly string[]>([]);
	const lastPress = useRef<{ square: string; button: number } | null>(null);
	const [premove, setPremove] = usePremove({ fen, canMove, canPremove, onMove });
	const ownColor = playing === "white" ? "w" : "b";
	const isOwn = (square: string) => pieceColor(fen, square) === ownColor;

	// A piece selected during the opponent's move stays selected, unless it was captured.
	const [shownFen, setShownFen] = useState(fen);
	if (shownFen !== fen) {
		setShownFen(fen);
		setPromotion(null);
		setDrawn([]);
		if (selected && !isOwn(selected)) {
			setSelected(null);
		}
	}

	useEffect(() => {
		if (!premove && !selected && !promotion) {
			return;
		}
		const onKeyDown = (event: KeyboardEvent) => {
			if (event.key === "Escape") {
				setPremove(null);
				setSelected(null);
				setPromotion(null);
			}
		};
		window.addEventListener("keydown", onKeyDown);
		return () => {
			window.removeEventListener("keydown", onKeyDown);
		};
	}, [premove, selected, promotion, setPremove]);

	/** Play or prepare a move. True if the piece may stay on the target square. */
	function tryMove(from: string, to: string): boolean {
		if (canMove) {
			if (needsPromotion(fen, from, to)) {
				setPromotion({ from, to });
				return false;
			}
			const move = findMove(fen, from, to);
			if (move) {
				setSelected(null);
				onMove(move.lan);
			}
			return move !== undefined;
		}
		if (canPremove && isOwn(from) && premoveTargets(fen, from).includes(to)) {
			setSelected(null);
			setPremove({ from, to });
			onPremoveSet?.();
			return true;
		}
		return false;
	}

	function handleSquareClick(square: string) {
		setDrawn([]);
		if (!canMove && !canPremove) {
			return;
		}
		if (premove) {
			setPremove(null);
		} else if (selected && selected !== square && !isOwn(square)) {
			tryMove(selected, square);
			setSelected(null);
			return;
		}
		setSelected(isOwn(square) && selected !== square ? square : null);
	}

	function handleDrop(from: string, to: string | null): boolean {
		setDragged(null);
		if (from === to) {
			setSelected(from);
			return false;
		}
		return to !== null && tryMove(from, to);
	}

	function handleRightClick(square: string) {
		if (premove) {
			setPremove(null);
		} else if (allowDrawing) {
			setDrawn(
				drawn.includes(square)
					? drawn.filter((other) => other !== square)
					: [...drawn, square],
			);
		}
	}

	/** Pressing and releasing on one square is a click; releasing elsewhere drew an arrow. */
	function handleMouseUp(square: string, button: number) {
		if (button === RIGHT_BUTTON && lastPress.current?.square === square) {
			handleRightClick(square);
		}
	}

	/**
	 * macOS sends this event when the right button goes down, before it is known whether an arrow
	 * follows, so right-button presses wait for the release. Ctrl+click has no such press.
	 */
	function handleContextMenu(square: string) {
		if (lastPress.current?.button !== RIGHT_BUTTON) {
			handleRightClick(square);
		}
	}

	function choosePromotion(piece: string) {
		if (promotion) {
			onMove(`${promotion.from}${promotion.to}${piece}`);
		}
		setPromotion(null);
		setSelected(null);
	}

	const squareStyles: Record<string, CSSProperties> = {};
	const addStyle = (square: string, style: CSSProperties) => {
		squareStyles[square] = { ...squareStyles[square], ...style };
	};
	for (const [square, kind] of Object.entries(marks)) {
		addStyle(square, MARK_STYLES[kind]);
	}
	for (const square of drawn) {
		addStyle(square, DRAWN_STYLE);
	}
	const king = checkedKing(fen);
	if (king) {
		addStyle(king, CHECK_STYLE);
	}
	if (premove) {
		addStyle(premove.from, PREMOVE_STYLE);
		addStyle(premove.to, PREMOVE_STYLE);
	}
	const active = dragged ?? selected;
	if (active) {
		addStyle(active, SELECTED_STYLE);
		const targets = canMove
			? legalMovesFrom(fen, active).map((move) => move.to)
			: canPremove
				? premoveTargets(fen, active)
				: [];
		for (const square of targets) {
			addStyle(square, pieceColor(fen, square) ? CAPTURE_STYLE : TARGET_STYLE);
		}
	}

	return (
		<div className="board" role="group" aria-label={label}>
			<Chessboard
				options={{
					position: premove ? withPieceMoved(fen, premove.from, premove.to) : fen,
					boardOrientation: orientation,
					allowDragging: canMove || canPremove,
					canDragPiece: ({ piece }) => piece.pieceType.startsWith(ownColor),
					dragActivationDistance: DRAG_DISTANCE_PX,
					allowDrawingArrows: allowDrawing,
					arrowOptions: DRAWING_OPTIONS,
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
					dropSquareStyle: DROP_STYLE,
					draggingPieceStyle: DRAGGED_STYLE,
					draggingPieceGhostStyle: DRAG_GHOST_STYLE,
					onPieceDrag: ({ square }) => {
						setPremove(null);
						setDragged(square);
					},
					onPieceDragCancel: () => {
						setDragged(null);
					},
					onPieceDrop: ({ sourceSquare, targetSquare }) =>
						handleDrop(sourceSquare, targetSquare),
					onSquareClick: ({ square }) => {
						handleSquareClick(square);
					},
					onSquareMouseDown: ({ square }, { button }) => {
						lastPress.current = { square, button };
					},
					onSquareMouseUp: ({ square }, { button }) => {
						handleMouseUp(square, button);
					},
					onSquareRightClick: ({ square }) => {
						handleContextMenu(square);
					},
				}}
			/>
			<span className="visually-hidden" aria-live="polite">
				{premove && `Premove from ${premove.from} to ${premove.to}. Escape cancels it.`}
			</span>
			{promotion && (
				<PromotionPicker
					square={promotion.to}
					side={playing}
					orientation={orientation}
					onChoose={choosePromotion}
					onCancel={() => {
						setPromotion(null);
					}}
				/>
			)}
		</div>
	);
}
