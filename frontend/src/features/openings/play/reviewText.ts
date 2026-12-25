import type { ReviewedMove, ReviewVerdict, TheoryMove } from "../api";
import type { MoveMark } from "../trainer/MoveList";
import { costInWords } from "./playText";

/** How each verdict looks. The symbol and the word carry the meaning; colour repeats it. */
export const VERDICTS: Record<ReviewVerdict, MoveMark> = {
	theory: { symbol: "≡", label: "Theory", tone: "good" },
	good: { symbol: "✓", label: "Good", tone: "good" },
	inaccuracy: { symbol: "~", label: "Inaccuracy", tone: "warn" },
	mistake: { symbol: "✗", label: "Mistake", tone: "bad" },
	unknown: { symbol: "?", label: "Not checked", tone: "neutral" },
};

export const VERDICT_ORDER: readonly ReviewVerdict[] = [
	"theory",
	"good",
	"inaccuracy",
	"mistake",
	"unknown",
];

/** Early moves are in most courses; a few names are enough. */
const SHOWN_COURSES = 2;

/** Who plays a theory move: some of the courses, or the opening it belongs to. */
export function playedBy({ courses, opening }: TheoryMove): string {
	const names = courses.slice(0, SHOWN_COURSES).map((course) => course.name);
	const more = courses.length - names.length;
	return names.length === 0
		? (opening ?? "")
		: `${names.join(", ")}${more > 0 ? ` and ${String(more)} more` : ""}`;
}

/** The marks for the move list: one for each of the user's moves. */
export function reviewMarks(moves: readonly ReviewedMove[]): Record<number, MoveMark> {
	return Object.fromEntries(
		moves.flatMap(({ ply, verdict }) => (verdict ? [[ply, VERDICTS[verdict]]] : [])),
	);
}

export function countVerdicts(moves: readonly ReviewedMove[]): [ReviewVerdict, number][] {
	return VERDICT_ORDER.map((verdict): [ReviewVerdict, number] => [
		verdict,
		moves.filter((move) => move.verdict === verdict).length,
	]).filter(([, count]) => count > 0);
}

/** What the user's move costs, whether or not theory plays it. */
export function moveCost({ engine }: ReviewedMove): string {
	if (!engine) {
		return costInWords(null);
	}
	if (engine.move_mate !== null && engine.move_mate < 0) {
		return `It allows a forced mate in ${String(-engine.move_mate)}.`;
	}
	if (engine.best_mate !== null && engine.best_mate > 0 && engine.move_mate === null) {
		return `It misses a forced mate in ${String(engine.best_mate)}.`;
	}
	return costInWords(engine.loss_cp);
}
