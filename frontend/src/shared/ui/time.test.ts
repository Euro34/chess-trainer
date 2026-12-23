import { describe, expect, it } from "vitest";

import { formatRelative, isDueToday } from "./time";

const NOW = new Date(2026, 11, 23, 12, 0);

function later(ms: number): Date {
	return new Date(NOW.getTime() + ms);
}

describe("formatRelative", () => {
	it.each([
		[later(20_000), "in less than a minute"],
		[later(-20_000), "now"],
		[later(10 * 60_000), "in 10 minutes"],
		[later(-2 * 3_600_000), "2 hours ago"],
		[later(3 * 86_400_000), "in 3 days"],
		[later(86_400_000), "tomorrow"],
	])("formats %s as %j", (date, expected) => {
		expect(formatRelative(date, NOW)).toBe(expected);
	});
});

describe("isDueToday", () => {
	it("counts anything up to the end of the local day", () => {
		expect(isDueToday(new Date(2026, 11, 23, 23, 59), NOW)).toBe(true);
		expect(isDueToday(new Date(2026, 11, 20), NOW)).toBe(true);
		expect(isDueToday(new Date(2026, 11, 24, 0, 1), NOW)).toBe(false);
	});
});
