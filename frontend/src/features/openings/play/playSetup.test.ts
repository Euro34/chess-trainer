import { describe, expect, it } from "vitest";

import type { BlockOut } from "../api";
import { blockedFor, DEFAULT_SETUP, newGame, parseSetup, playUrl } from "./playSetup";

const E5 = { uci: "e7e5", san: "e5" };
const BLOCKS: BlockOut[] = [
	{ id: 1, side: "white", moves: [], move: E5, position_key: "after e4", opening: null },
	{ id: 2, side: "white", moves: [], move: null, position_key: null, opening: "Pirc Defense" },
	{ id: 3, side: "black", moves: [], move: null, position_key: null, opening: "Italian Game" },
];

describe("play setup", () => {
	it("survives the trip through the URL", () => {
		const setup = {
			mode: "rated",
			side: "black",
			surprise: "often",
			startRating: 1600,
		} as const;
		const url = new URL(playUrl(setup), "http://localhost");
		expect(url.pathname).toBe("/openings/play");
		expect(parseSetup(url.searchParams)).toEqual(setup);
	});

	it("uses the defaults for missing or unknown values", () => {
		const setup = parseSetup(new URLSearchParams("side=green&start=5000"));
		expect(setup).toEqual(DEFAULT_SETUP);
	});

	it("picks a side for every new game when it is random", () => {
		const sides = Array.from({ length: 60 }, () => {
			return newGame({ ...DEFAULT_SETUP, side: "random" }, []).side;
		});
		expect(new Set(sides)).toEqual(new Set(["white", "black"]));
	});

	it("sends only the blocks for the side that is played", () => {
		expect(blockedFor("white", BLOCKS)).toEqual({
			moves: [{ position_key: "after e4", uci: "e7e5" }],
			openings: ["Pirc Defense"],
		});
		expect(newGame({ ...DEFAULT_SETUP, side: "black" }, BLOCKS).blocked).toEqual({
			moves: [],
			openings: ["Italian Game"],
		});
	});
});
