import type {
	Estimate,
	OpeningRow,
	ResultStats,
	SkipCount,
	TimeClass,
	TimeClassFilter,
} from "./api";

const PERCENT = 100;
const CENTIPAWNS_PER_PAWN = 100;
const TENTHS = 10;

export const IMPORT_COUNTS = [50, 100, 200, 500] as const;

export const TIME_CLASS_NAMES: Record<TimeClass, string> = {
	bullet: "Bullet",
	blitz: "Blitz",
	rapid: "Rapid",
	daily: "Daily",
	unknown: "Unknown",
};

export const TIME_CLASS_FILTERS: readonly { value: TimeClassFilter; label: string }[] = [
	{ value: "all", label: "All" },
	{ value: "bullet", label: "Bullet" },
	{ value: "blitz", label: "Blitz" },
	{ value: "rapid", label: "Rapid" },
	{ value: "daily", label: "Daily" },
];

export const LABEL_NAMES: Record<ResultStats["label"], string> = {
	strong: "Strong",
	needs_work: "Needs work",
	too_few_games: "Too few games",
	no_clear_difference: "No clear difference",
};

const SKIP_REASONS: Record<SkipCount["reason"], string> = {
	variant: "chess variants",
	custom_start: "games from a custom position",
	no_moves: "games without moves",
	unreadable: "games whose moves could not be read",
	player_not_in_game: "games of other players",
	result_mismatch: "games with conflicting results",
	missing_fields: "games with missing data",
};

/** "54%" */
export function formatPercent(value: number): string {
	return `${String(Math.round(value * PERCENT))}%`;
}

/** A score as a percentage with its interval: "54% (41–67%)". */
export function formatScore(score: Estimate): string {
	if (score.mean === null) {
		return "–";
	}
	const low = Math.round(Math.max(0, score.interval?.low ?? 0) * PERCENT);
	const interval = score.interval
		? ` (${String(low)}–${formatPercent(Math.min(1, score.interval.high))})`
		: "";
	return `${formatPercent(score.mean)}${interval}`;
}

function signed(value: number): string {
	const rounded = Math.round(value * PERCENT);
	return `${rounded > 0 ? "+" : rounded < 0 ? "−" : "±"}${String(Math.abs(rounded))}`;
}

/** Performance against expectation in percentage points: "+6 (−3 to +15)". */
export function formatPerformance(performance: Estimate): string {
	if (performance.mean === null) {
		return "–";
	}
	const interval = performance.interval
		? ` (${signed(performance.interval.low)} to ${signed(performance.interval.high)})`
		: "";
	return `${signed(performance.mean)}${interval}`;
}

/** An evaluation from my side in pawns: "+0.4", "−1.2". */
export function formatPawns(centipawns: number): string {
	const pawns = centipawns / CENTIPAWNS_PER_PAWN;
	// Round half away from zero first: toFixed alone turns 0.35 into "0.3" (binary floats).
	const text = (Math.round(Math.abs(pawns) * TENTHS) / TENTHS).toFixed(1);
	if (text === "0.0") {
		return "0.0";
	}
	return `${pawns > 0 ? "+" : "−"}${text}`;
}

/** "3 chess variants, 1 game without moves" */
export function describeSkipped(skipped: readonly SkipCount[]): string {
	return skipped.map((item) => `${String(item.count)} ${SKIP_REASONS[item.reason]}`).join(", ");
}

/** Why an opening got its label, in one sentence. */
export function describeLabel(stats: ResultStats, minGames: number): string {
	const { performance } = stats;
	const { mean, interval } = performance;
	if (stats.label === "too_few_games" || mean === null || interval === null) {
		return `${String(performance.n)} games with ratings; a label needs at least ${String(minGames)}.`;
	}
	const range = `${signed(interval.low)} to ${signed(interval.high)}`;
	switch (stats.label) {
		case "strong":
			return `Above what the ratings predict: ${signed(mean)} points per 100 games (95% interval ${range}).`;
		case "needs_work":
			return `Below what the ratings predict: ${signed(mean)} points per 100 games (95% interval ${range}).`;
		case "no_clear_difference":
			return `Can't tell from luck yet: ${signed(mean)} points per 100 games, but it could be anywhere from ${range}.`;
	}
}

/** "Not checked yet" until the engine check has run on these games. */
export function evaluationText(evaluation: OpeningRow["evaluation"]): string {
	const { average_cp: average, averaged_games: games, checked } = evaluation;
	if (checked === 0) {
		return "Not checked yet";
	}
	return average === null ? "–" : `${formatPawns(average)} (${String(games)})`;
}
