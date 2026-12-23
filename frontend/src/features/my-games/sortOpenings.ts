import type { OpeningRow } from "./api";

export type SortKey = "games" | "score" | "performance" | "evaluation" | "name";
export type SortDirection = "ascending" | "descending";

export interface Sort {
	key: SortKey;
	direction: SortDirection;
}

export const DEFAULT_SORT: Sort = { key: "games", direction: "descending" };

/** The value a column sorts by; rows without one sort last whatever the direction. */
function sortValue(row: OpeningRow, key: SortKey): number | string | null {
	switch (key) {
		case "games":
			return row.stats.games;
		case "score":
			return row.stats.score.mean;
		case "performance":
			return row.stats.performance.mean;
		case "evaluation":
			return row.evaluation.average_cp;
		case "name":
			return `${row.family} ${row.variation ?? ""}`;
	}
}

/** Rows sorted by a column; ties keep the most played first. */
export function sortRows(rows: readonly OpeningRow[], sort: Sort): OpeningRow[] {
	const sign = sort.direction === "ascending" ? 1 : -1;
	return [...rows].sort((a, b) => {
		const left = sortValue(a, sort.key);
		const right = sortValue(b, sort.key);
		if (left === null || right === null) {
			return left === right ? b.stats.games - a.stats.games : left === null ? 1 : -1;
		}
		const order =
			typeof left === "string" || typeof right === "string"
				? String(left).localeCompare(String(right))
				: left - right;
		return order === 0 ? b.stats.games - a.stats.games : sign * order;
	});
}

/** Clicking a column sorts by it; clicking it again reverses the order. */
export function nextSort(current: Sort, key: SortKey): Sort {
	if (current.key === key) {
		return { key, direction: current.direction === "ascending" ? "descending" : "ascending" };
	}
	return { key, direction: key === "name" ? "ascending" : "descending" };
}
