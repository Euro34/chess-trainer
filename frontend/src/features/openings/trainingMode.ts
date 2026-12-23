export type TrainingMode = "learn" | "practice";

const MODES: readonly TrainingMode[] = ["learn", "practice"];

/** Read ?mode= from the URL; anything unknown falls back to Learn. */
export function parseTrainingMode(value: string | null): TrainingMode {
	return MODES.find((mode) => mode === value) ?? "learn";
}
