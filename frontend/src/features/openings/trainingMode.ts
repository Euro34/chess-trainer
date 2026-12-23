export type TrainingMode = "learn" | "practice" | "mixed" | "review";

/** What a line's page can show: a training mode, or the line to look through ("view"). */
export type PageMode = TrainingMode | "view";

/** The modes offered by the switch on a line's page. */
export const SWITCH_MODES: readonly PageMode[] = ["learn", "practice", "view"];

/** Modes a line's URL may name; mixed practice has its own page. */
const URL_MODES: readonly PageMode[] = ["learn", "practice", "review", "view"];

export const MODE_LABELS: Record<PageMode, string> = {
	learn: "Learn",
	practice: "Practice this line",
	mixed: "Mixed practice",
	review: "Review",
	view: "View",
};

/** Read ?mode= from the URL; anything unknown falls back to Learn. */
export function parsePageMode(value: string | null): PageMode {
	return URL_MODES.find((mode) => mode === value) ?? "learn";
}
