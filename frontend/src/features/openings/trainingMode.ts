export type TrainingMode = "learn" | "practice";

export const TRAINING_MODES: readonly TrainingMode[] = ["learn", "practice"];

export const MODE_LABELS: Record<TrainingMode, string> = {
	learn: "Learn",
	practice: "Practice this line",
};

/** Read ?mode= from the URL; anything unknown falls back to Learn. */
export function parseTrainingMode(value: string | null): TrainingMode {
	return TRAINING_MODES.find((mode) => mode === value) ?? "learn";
}
