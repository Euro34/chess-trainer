import { describe, expect, it } from "vitest";

import { newGame, parseSetup, playUrl } from "./playSetup";

describe("play setup", () => {
	it("survives the trip through the URL", () => {
		const setup = { side: "black", surprise: "often" } as const;
		const url = new URL(playUrl(setup), "http://localhost");
		expect(url.pathname).toBe("/openings/play");
		expect(parseSetup(url.searchParams)).toEqual(setup);
	});

	it("uses the defaults for missing or unknown values", () => {
		const setup = parseSetup(new URLSearchParams("side=green"));
		expect(setup).toEqual({ side: "white", surprise: "sometimes" });
	});

	it("picks a side for every new game when it is random", () => {
		const sides = Array.from({ length: 60 }, () => {
			return newGame({ side: "random", surprise: "never" }).side;
		});
		expect(new Set(sides)).toEqual(new Set(["white", "black"]));
	});
});
