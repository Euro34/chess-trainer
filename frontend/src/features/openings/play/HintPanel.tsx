import type { PlayHint, PlayHintRequest } from "../api";
import { CourseLink } from "../CourseLink";
import { pawns, SHOWN_COST_CP } from "./playText";

type HintSource = PlayHintRequest["source"];

interface HintPanelProps {
	hint: PlayHint | null;
	movesShown: boolean;
	status: "idle" | "loading" | "error";
	/** True while it is not the user's turn. */
	disabled: boolean;
	onAsk: (source: HintSource) => void;
	onShowMoves: () => void;
}

/** Help in two steps, from the user's courses or from the engine: the pieces, then the moves. */
export function HintPanel({
	hint,
	movesShown,
	status,
	disabled,
	onAsk,
	onShowMoves,
}: HintPanelProps) {
	const ask = (source: HintSource, label: string) => (
		<button
			type="button"
			className="button"
			disabled={disabled || status === "loading" || hint?.source === source}
			onClick={() => {
				onAsk(source);
			}}
		>
			{label}
		</button>
	);
	return (
		<div className="hint-panel">
			<div aria-live="polite">
				{status === "loading" && <p className="muted">Looking for a hint…</p>}
				{status === "error" && <p>The hint could not be loaded. Please try again.</p>}
				{status === "idle" && hint && (
					<HintText hint={hint} movesShown={movesShown} onShowMoves={onShowMoves} />
				)}
			</div>
			<div className="hint-panel__buttons">
				{ask("course", "Course hint")}
				{ask("engine", "Engine hint")}
			</div>
		</div>
	);
}

function engineRank(index: number, loss: number): string {
	if (index === 0) {
		return "the engine's best move";
	}
	return loss < SHOWN_COST_CP
		? "about as good as the best"
		: `${pawns(loss)} pawns behind the best`;
}

function HintText({
	hint,
	movesShown,
	onShowMoves,
}: Pick<HintPanelProps, "movesShown" | "onShowMoves"> & { hint: PlayHint }) {
	const fromCourse = hint.source === "course";
	if (hint.moves.length === 0) {
		return (
			<p>
				{fromCourse
					? "Your courses do not reach this position. The engine can still help."
					: "The engine is not available right now."}
			</p>
		);
	}
	if (!movesShown) {
		return (
			<div className="button-row">
				<p className="trainer__hint">
					{fromCourse ? "Your courses move" : "The engine likes to move"}{" "}
					{hint.moves.length === 1 ? "the marked piece" : "one of the marked pieces"}.
				</p>
				<button type="button" className="button button--small" onClick={onShowMoves}>
					{hint.moves.length === 1 ? "Show the move" : "Show the moves"}
				</button>
			</div>
		);
	}
	return (
		<ul className="hint-moves" aria-label={fromCourse ? "Course moves" : "Engine moves"}>
			{hint.moves.map(({ move, loss_cp: loss, courses }, index) => (
				<li key={move.uci} className="hint-moves__item">
					<strong>{move.san}</strong>
					{!fromCourse && <span className="muted">{engineRank(index, loss ?? 0)}</span>}
					{courses.map((course) => (
						<CourseLink key={course.id} {...course} />
					))}
				</li>
			))}
		</ul>
	);
}
