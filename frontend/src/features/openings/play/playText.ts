import type { EvaluationBand, KeyFactor, PlayMoveResponse } from "../api";
import type { FeedbackMessage } from "../trainer/feedback";

const CENTIPAWNS_PER_PAWN = 100;

export const BAND_LABELS: Record<EvaluationBand, string> = {
	clearly_better: "I am clearly better",
	slightly_better: "I am slightly better",
	equal: "About equal",
	slightly_worse: "I am slightly worse",
	clearly_worse: "I am clearly worse",
};

export const FACTOR_LABELS: Record<KeyFactor, string> = {
	"king-safety": "King safety",
	"pawn-structure": "Pawn structure",
	"piece-activity": "Piece activity",
	space: "Space",
	development: "Development",
	"centre-control": "Control of the centre",
	material: "Material",
};

/** Smaller losses are engine noise: the move is about as good as the best one. */
export const SHOWN_COST_CP = 10;

export function pawns(centipawns: number): string {
	return (centipawns / CENTIPAWNS_PER_PAWN).toFixed(1);
}

/** Explains a move the user can take back or play anyway, without naming the right one. */
export function playFeedback(response: PlayMoveResponse): FeedbackMessage {
	const played = response.move.san;
	switch (response.result) {
		case "known_mistake":
			return {
				tone: "bad",
				symbol: "✗",
				label: "Mistake",
				title: response.mistake?.title ?? `${played} is a mistake`,
				body: response.mistake?.reason ?? "",
			};
		case "engine_mistake":
			return {
				tone: "bad",
				symbol: "✗",
				label: "Mistake",
				title: `${played} is a mistake`,
				body: response.in_repertoire
					? "It is not in your repertoire, and there are clearly better moves."
					: "There is a clearly better move here.",
			};
		case "other_opening":
			return {
				tone: "info",
				symbol: "↪",
				label: "Another opening",
				title: `${played} leads to **${response.other_opening?.name ?? "another opening"}**`,
				body: response.engine?.costly
					? "None of your courses for this side plays it, and there are clearly better moves."
					: "None of your courses for this side plays it.",
			};
		case "playable":
			return {
				tone: "neutral",
				symbol: "≈",
				label: "Playable",
				title: `${played} is playable, but not in your repertoire`,
				body: "The engine finds it fine, but your courses play something else.",
			};
		case "unknown":
		case "book":
		case "good_reply":
			return {
				tone: "neutral",
				symbol: "?",
				label: "Not covered",
				title: `${played} is not in your repertoire`,
				body: "The engine could not check it, so this says nothing about whether it is good or bad.",
			};
	}
}
