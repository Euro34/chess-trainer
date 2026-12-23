const MINUTE_MS = 60_000;
const HOUR_MS = 60 * MINUTE_MS;
const DAY_MS = 24 * HOUR_MS;

const relative = new Intl.RelativeTimeFormat("en", { numeric: "auto" });

/** "in 10 minutes", "in 3 days", "2 hours ago", "now": a time relative to `now`. */
export function formatRelative(date: Date, now: Date = new Date()): string {
	const diff = date.getTime() - now.getTime();
	const size = Math.abs(diff);
	if (size < MINUTE_MS) {
		return diff > 0 ? "in less than a minute" : "now";
	}
	if (size < HOUR_MS) {
		return relative.format(Math.round(diff / MINUTE_MS), "minute");
	}
	if (size < DAY_MS) {
		return relative.format(Math.round(diff / HOUR_MS), "hour");
	}
	return relative.format(Math.round(diff / DAY_MS), "day");
}

/** True when `date` falls on the same local calendar day as `now`, or earlier. */
export function isDueToday(date: Date, now: Date = new Date()): boolean {
	const endOfToday = new Date(now);
	endOfToday.setHours(23, 59, 59, 999);
	return date.getTime() <= endOfToday.getTime();
}
