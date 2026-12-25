import { keepPreviousData, useQuery } from "@tanstack/react-query";

import { apiPost } from "../api/client";
import type { components } from "../api/schema";

export type Evaluation = components["schemas"]["EvaluationResponse"];
/** What the evaluation bar needs, always from White's point of view. */
export type PositionScore = Pick<Evaluation, "available" | "outcome" | "score_cp" | "mate">;
export type TopLines = components["schemas"]["TopLinesResponse"];
export type TopLine = components["schemas"]["TopLine"];

const CENTIPAWNS_PER_PAWN = 100;
/*
 * Turns centipawns into an expected score between 0 and 1 (a logistic curve, the same shape
 * Lichess uses for its evaluation bar), so +1 looks clearly better while +8 and +12 look alike.
 */
const WIN_CHANCE_SLOPE = 0.00368208;

/** The engine's view of a position, cached per position for the whole session. */
export function useEvaluation(fen: string) {
	return useQuery({
		queryKey: ["evaluation", fen],
		queryFn: ({ signal }) => apiPost<Evaluation>("/analysis/evaluate", { fen }, { signal }),
		staleTime: Infinity,
		// Keep the bar where it was while the next position is analysed.
		placeholderData: keepPreviousData,
	});
}

/**
 * The engine's three best continuations from a position, cached per position. While not
 * `enabled`, only a cached answer is shown.
 */
export function useTopLines(fen: string, enabled = true) {
	return useQuery({
		queryKey: ["top-lines", fen],
		queryFn: ({ signal }) => apiPost<TopLines>("/analysis/top-lines", { fen }, { signal }),
		enabled,
		staleTime: Infinity,
	});
}

/** The score of a position is that of its best line. */
export function scoreOf({ available, outcome, lines }: TopLines): PositionScore {
	const best = lines[0];
	return { available, outcome, score_cp: best?.score_cp ?? null, mate: best?.mate ?? null };
}

/** White's share of the bar, from 0 to 1. */
export function whiteShare(evaluation: PositionScore, whiteToMove: boolean): number {
	if (evaluation.outcome === "checkmate") {
		// The side to move has been mated.
		return whiteToMove ? 0 : 1;
	}
	if (evaluation.outcome !== null) {
		return 0.5;
	}
	if (evaluation.mate !== null) {
		return evaluation.mate > 0 ? 1 : 0;
	}
	const cp = evaluation.score_cp ?? 0;
	return 1 / (1 + Math.exp(-WIN_CHANCE_SLOPE * cp));
}

/** "+0.4", "−1.3", "M3", "−M2", "1–0", "½–½": always from White's point of view. */
export function formatEvaluation(evaluation: PositionScore, whiteToMove: boolean): string {
	if (evaluation.outcome === "checkmate") {
		return whiteToMove ? "0–1" : "1–0";
	}
	if (evaluation.outcome !== null) {
		return "½–½";
	}
	return formatScore(evaluation.score_cp ?? 0, evaluation.mate);
}

/** "+0.4", "−1.3", "M3", "−M2" for a score from White's point of view. */
export function formatScore(scoreCp: number, mate: number | null): string {
	if (mate !== null) {
		return mate > 0 ? `M${String(mate)}` : `−M${String(-mate)}`;
	}
	const pawns = (Math.abs(scoreCp) / CENTIPAWNS_PER_PAWN).toFixed(1);
	if (pawns === "0.0") {
		return "0.0";
	}
	return scoreCp > 0 ? `+${pawns}` : `−${pawns}`;
}

/** A sentence for screen readers, e.g. "White is better, +1.2". */
export function describeEvaluation(evaluation: PositionScore, whiteToMove: boolean): string {
	const value = formatEvaluation(evaluation, whiteToMove);
	if (evaluation.outcome === "checkmate") {
		return `Checkmate, ${whiteToMove ? "Black" : "White"} has won`;
	}
	if (evaluation.outcome !== null) {
		return `Draw (${evaluation.outcome})`;
	}
	if (evaluation.mate !== null) {
		const side = evaluation.mate > 0 ? "White" : "Black";
		return `${side} has a forced mate in ${String(Math.abs(evaluation.mate))}`;
	}
	const share = whiteShare(evaluation, whiteToMove);
	const EVEN_MARGIN = 0.05;
	if (Math.abs(share - 0.5) < EVEN_MARGIN) {
		return `About equal, ${value}`;
	}
	return `${share > 0.5 ? "White" : "Black"} is better, ${value}`;
}
