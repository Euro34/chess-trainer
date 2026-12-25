import type { Advantage, EvaluationBand } from "../api";

/** What is chosen so far. The page keeps it, so looking at the analysis loses nothing. */
export interface AnswerDraft {
	evaluation: EvaluationBand | null;
	advantages: readonly Advantage[];
	plan: number | null;
}

export interface PlayAnswers {
	evaluation: EvaluationBand;
	/** Null when the question was not asked, like `plan`. */
	advantages: Advantage[] | null;
	plan: number | null;
}

export const NO_ANSWERS: AnswerDraft = { evaluation: null, advantages: [], plan: null };
