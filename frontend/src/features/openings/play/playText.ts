import type { Advantage, EvaluationBand, PlayMoveResponse } from "../api";

const CENTIPAWNS_PER_PAWN = 100;

export const BAND_LABELS: Record<EvaluationBand, string> = {
	clearly_better: "I am clearly better",
	slightly_better: "I am slightly better",
	equal: "About equal",
	slightly_worse: "I am slightly worse",
	clearly_worse: "I am clearly worse",
};

export const ADVANTAGE_LABELS: Record<Advantage, string> = {
	"king-safety": "My king is safer",
	"pawn-structure": "Better pawn structure",
	"piece-activity": "More active pieces",
	space: "More space",
	development: "Better development",
	"centre-control": "More control of the centre",
	material: "More material",
	none: "No clear advantage",
};

/** Switch one answer on or off. "No clear advantage" cannot stand next to an advantage. */
export function toggleAdvantage(chosen: readonly Advantage[], value: Advantage): Advantage[] {
	if (chosen.includes(value)) {
		return chosen.filter((item) => item !== value);
	}
	return value === "none" ? ["none"] : [...chosen.filter((item) => item !== "none"), value];
}

export function listAdvantages(items: readonly Advantage[]): string {
	return items.map((item) => ADVANTAGE_LABELS[item]).join(", ");
}

/** Smaller losses are engine noise: the move is about as good as the best one. */
export const SHOWN_COST_CP = 10;

export function pawns(centipawns: number): string {
	return (centipawns / CENTIPAWNS_PER_PAWN).toFixed(1);
}

/** What a move cost, in a sentence. */
export function costInWords(loss: number | null): string {
	if (loss === null) {
		return "The engine could not say what it costs.";
	}
	return loss < SHOWN_COST_CP
		? "It is about as good as the engine's best move."
		: `It is about ${pawns(loss)} pawns worse than the engine's best move.`;
}

function engineBody({ engine, other_opening: opening }: PlayMoveResponse): string {
	const leads = opening ? ` It leads to the **${opening.name}**.` : "";
	if (!engine) {
		return `The engine could not check it, so it may be good or bad.${leads}`;
	}
	if (engine.move_mate !== null && engine.move_mate < 0) {
		return `It allows a forced mate.${leads}`;
	}
	if (engine.best_mate !== null && engine.best_mate > 0) {
		return `It misses a forced mate.${leads}`;
	}
	return `It costs about **${pawns(engine.loss_cp)} pawns**.${leads}`;
}

/** Explains why the game stopped at a move, without naming the right one. */
export function mistakeText(response: PlayMoveResponse): { title: string; body: string } {
	const { mistake, move } = response;
	if (mistake) {
		return { title: mistake.title, body: mistake.reason };
	}
	return {
		title: response.counts_as_mistake
			? `${move.san} is a mistake`
			: `${move.san} is not in your courses`,
		body: engineBody(response),
	};
}
