export type TrainingMode = "learn" | "practice" | "mixed" | "review";

/** The modes offered by the switch on a line's trainer page. */
export const TRAINING_MODES: readonly TrainingMode[] = ["learn", "practice"];

/** Modes a line's trainer URL may name; mixed practice has its own page. */
const URL_MODES: readonly TrainingMode[] = ["learn", "practice", "review"];

export const MODE_LABELS: Record<TrainingMode, string> = {
	learn: "Learn",
	practice: "Practice this line",
	mixed: "Mixed practice",
	review: "Review",
};

/** Read ?mode= from the URL; anything unknown falls back to Learn. */
export function parseTrainingMode(value: string | null): TrainingMode {
	return URL_MODES.find((mode) => mode === value) ?? "learn";
}
