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

export function pawns(centipawns: number): string {
	return (centipawns / CENTIPAWNS_PER_PAWN).toFixed(1);
}

/** Explains a move that has to be taken back, without naming the right one. */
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
				body: response.surprise
					? "There is a clearly better answer to the opponent's play. Take back and look again."
					: "It is not in your repertoire, and it costs too much. Take back and try again.",
			};
		case "other_opening":
			return {
				tone: "info",
				symbol: "↪",
				label: "Another opening",
				title: `${played} leads to **${response.other_opening?.name ?? "another opening"}**`,
				body: "None of your courses for this side plays it. Take back and try again.",
			};
		case "playable":
			return {
				tone: "neutral",
				symbol: "≈",
				label: "Playable",
				title: `${played} is playable, but not in your repertoire`,
				body: "The engine finds it fine. Take back and find a move from your courses.",
			};
		case "unknown":
		case "book":
		case "good_reply":
			return {
				tone: "neutral",
				symbol: "?",
				label: "Not covered",
				title: `${played} is not in your repertoire`,
				body: "The engine could not check it, so this says nothing about whether it is good or bad. Take back and try again.",
			};
	}
}
