import type { EngineOut, JudgeMoveResponse } from "../api";

/** How a result looks. The symbol and the title carry the meaning; colour only repeats it. */
export type FeedbackTone = "good" | "info" | "bad" | "neutral";

export interface FeedbackMessage {
	tone: FeedbackTone;
	symbol: string;
	title: string;
	body: string;
}

const CENTIPAWNS_PER_PAWN = 100;

/** "+0.4", "−1.3": an evaluation in pawns, with a real minus sign for screen readers. */
export function formatPawns(centipawns: number): string {
	const pawns = (centipawns / CENTIPAWNS_PER_PAWN).toFixed(1);
	return centipawns > 0 ? `+${pawns}` : pawns.replace("-", "−");
}

/** Only what the engine shows: a forced mate, or how much the evaluation changed. */
export function describeEngine(engine: EngineOut): string {
	const source = `(${engine.engine_name}, depth ${String(engine.depth)})`;
	const best = engine.best_move.san;
	if (engine.move_mate !== null && engine.move_mate < 0) {
		return `After this move the opponent has a forced mate in ${String(-engine.move_mate)} ${source}.`;
	}
	if (engine.best_mate !== null && engine.best_mate > 0) {
		return `${best} would have forced mate in ${String(engine.best_mate)} ${source}.`;
	}
	const loss = (engine.loss_cp / CENTIPAWNS_PER_PAWN).toFixed(1);
	return (
		`About ${loss} pawns worse than ${best}: the evaluation goes from ` +
		`${formatPawns(engine.best_score_cp)} to ${formatPawns(engine.move_score_cp)} for you ${source}.`
	);
}

/** The message for a judged move that did not simply continue the line. */
export function feedbackMessage(response: JudgeMoveResponse): FeedbackMessage {
	const played = response.move.san;
	const lineMove = response.expected_move?.san ?? "another move";
	switch (response.result) {
		case "expected":
			return { tone: "good", symbol: "✓", title: "Correct", body: "" };
		case "side_line":
			return {
				tone: "info",
				symbol: "↪",
				title: `${played} goes into another line`,
				body: response.continue_allowed
					? `This is "${response.side_line?.name ?? "another line"}" of this course. Continue there, or take back to stay in this line (${lineMove}).`
					: `This is "${response.side_line?.name ?? "another line"}" of this course. In review, take back and play this line's move.`,
			};
		case "other_opening":
			return {
				tone: "info",
				symbol: "↪",
				title: `${played} leads to another opening`,
				body: `This position belongs to ${response.other_opening?.name ?? "another opening"}. Take back to stay in this course, which plays ${lineMove}.${
					response.engine ? ` ${describeEngine(response.engine)}` : ""
				}`,
			};
		case "known_mistake":
			return {
				tone: "bad",
				symbol: "✗",
				title: response.mistake?.title ?? `${played} is a mistake`,
				body: response.mistake?.reason ?? "",
			};
		case "move_order":
			return {
				tone: "info",
				symbol: "↻",
				title: `Right idea, but this line plays ${lineMove} first`,
				body: `${played} is part of this line, just later. Take back and play ${lineMove}.`,
			};
		case "playable":
			return {
				tone: "neutral",
				symbol: "≈",
				title: "Playable, but outside this course",
				body: `The engine finds ${played} fine, but this course plays ${lineMove} here.${
					response.engine ? ` ${describeEngine(response.engine)}` : ""
				}`,
			};
		case "engine_mistake":
			return {
				tone: "bad",
				symbol: "✗",
				title: `${played} is a mistake`,
				body: response.engine ? describeEngine(response.engine) : "",
			};
		case "unknown":
			return {
				tone: "neutral",
				symbol: "?",
				title: "Not covered by this course",
				body: `${played} is not in this course, and the engine could not check it, so this says nothing about whether it is good or bad. This course plays ${lineMove} here.`,
			};
	}
}
