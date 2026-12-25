import type { EngineOut, JudgeMoveResponse } from "../api";

/** How a result looks. The symbol and the label carry the meaning; colour only repeats it. */
export type FeedbackTone = "good" | "info" | "bad" | "neutral";

export interface FeedbackMessage {
	tone: FeedbackTone;
	symbol: string;
	/** A short name for the kind of result, e.g. "Mistake" or "Another opening". */
	label: string;
	/** One line; notation in it is shown in bold, and `**words**` too. */
	title: string;
	body: string;
}

const CENTIPAWNS_PER_PAWN = 100;

/** "+0.4", "−1.3": an evaluation in pawns, with a real minus sign for screen readers. */
export function formatPawns(centipawns: number): string {
	const pawns = (centipawns / CENTIPAWNS_PER_PAWN).toFixed(1);
	return centipawns > 0 ? `+${pawns}` : pawns.replace("-", "−");
}

/** An engine score from the user's side: "+0.4", "−1.3", "M3" (you mate), "−M2" (you are mated). */
export function formatScore(centipawns: number, mate: number | null): string {
	if (mate === null) {
		return formatPawns(centipawns);
	}
	return mate > 0 ? `M${String(mate)}` : `−M${String(-mate)}`;
}

/** The engine's finding in a sentence, for a mistake the course does not describe. */
export function describeEngine(engine: EngineOut): string {
	const best = engine.best_move.san;
	if (engine.move_mate !== null && engine.move_mate < 0) {
		return `After this move the opponent has a **forced mate in ${String(-engine.move_mate)}**.`;
	}
	if (engine.best_mate !== null && engine.best_mate > 0) {
		return `${best} would have **forced mate in ${String(engine.best_mate)}**.`;
	}
	const loss = (engine.loss_cp / CENTIPAWNS_PER_PAWN).toFixed(1);
	return `It gives away about **${loss} pawns** compared with ${best}.`;
}

/** The message for a judged move that did not simply continue the line. */
export function feedbackMessage(response: JudgeMoveResponse): FeedbackMessage {
	const played = response.move.san;
	const lineMove = response.expected_move?.san;
	const stay = lineMove
		? `Take back and play ${lineMove} to stay in this line.`
		: "Take back to stay in this line.";
	switch (response.result) {
		case "expected":
			return { tone: "good", symbol: "✓", label: "Correct", title: "Correct", body: "" };
		case "side_line": {
			const name = response.side_line?.name ?? "another line";
			return {
				tone: "info",
				symbol: "↪",
				label: "Side line",
				title: `${played} leads into **${name}**`,
				body: response.continue_allowed
					? `That line is also part of this course. Continue there to learn it, or: ${stay}`
					: `That line is also part of this course, but in review you stay on this one. ${stay}`,
			};
		}
		case "other_opening":
			return {
				tone: "info",
				symbol: "↪",
				label: "Another opening",
				title: `${played} leads to **${response.other_opening?.name ?? "another opening"}**`,
				body: `This course does not cover that opening. ${stay}`,
			};
		case "known_mistake":
			return {
				tone: "bad",
				symbol: "✗",
				label: "Mistake",
				title: response.mistake?.title ?? `${played} is a mistake`,
				body: response.mistake?.reason ?? "",
			};
		case "move_order":
			return {
				tone: "info",
				symbol: "↻",
				label: "Move order",
				title: "Right idea, wrong order",
				body: `${played} belongs to this line, but later. ${
					lineMove ? `Play ${lineMove} first.` : "Take back and try again."
				}`,
			};
		case "playable":
			return {
				tone: "neutral",
				symbol: "≈",
				label: "Playable",
				title: `${played} is playable, but not this course's move`,
				body: `The engine finds it fine. ${stay}`,
			};
		case "engine_mistake":
			return {
				tone: "bad",
				symbol: "✗",
				label: "Mistake",
				title: `${played} is a mistake`,
				body: [
					response.other_opening && `It leads to **${response.other_opening.name}**.`,
					response.engine && describeEngine(response.engine),
					stay,
				]
					.filter(Boolean)
					.join(" "),
			};
		case "unknown":
			return {
				tone: "neutral",
				symbol: "?",
				label: "Not covered",
				title: `${played} is not covered by this course`,
				body: `The engine could not check it, so this says nothing about whether it is good or bad. ${stay}`,
			};
	}
}
