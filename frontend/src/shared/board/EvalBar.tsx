import type { BoardSide } from "./ChessBoard";
import { describeEvaluation, formatEvaluation, useEvaluation, whiteShare } from "./evaluation";

interface EvalBarProps {
	fen: string;
	/** The side at the bottom of the board; its colour is at the bottom of the bar too. */
	orientation: BoardSide;
}

const PERCENT = 100;

/** A vertical evaluation bar for the position on the board, from the engine. */
export function EvalBar({ fen, orientation }: EvalBarProps) {
	const evaluation = useEvaluation(fen);
	const whiteToMove = fen.split(" ")[1] !== "b";
	const data = evaluation.data;

	let share = 0.5;
	let value = "…";
	let label = "Engine evaluation: analysing the position";
	let state: "ready" | "loading" | "off" = "loading";
	if (evaluation.isError || data?.available === false) {
		value = "–";
		label = "Engine evaluation is not available";
		state = "off";
	} else if (data) {
		share = whiteShare(data, whiteToMove);
		value = formatEvaluation(data, whiteToMove);
		label = `Engine evaluation: ${describeEvaluation(data, whiteToMove)}`;
		state = evaluation.isPlaceholderData ? "loading" : "ready";
	}
	// The value sits at the end of the side that is better, like a score on its own colour.
	const whiteAhead = share >= 0.5;
	const valueAtBottom = whiteAhead === (orientation === "white");

	return (
		<div
			className={`eval-bar eval-bar--${state}`}
			role="img"
			aria-label={label}
			title={label}
			data-orientation={orientation}
		>
			<div
				className="eval-bar__white"
				style={{ height: `${String(share * PERCENT)}%` }}
				aria-hidden="true"
			/>
			<span
				className={`eval-bar__value eval-bar__value--${valueAtBottom ? "bottom" : "top"} eval-bar__value--on-${whiteAhead ? "white" : "black"}`}
				aria-hidden="true"
			>
				{value}
			</span>
		</div>
	);
}
