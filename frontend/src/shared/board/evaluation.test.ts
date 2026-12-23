import { describe, expect, it } from "vitest";

import { describeEvaluation, type Evaluation, formatEvaluation, whiteShare } from "./evaluation";

const BASE: Evaluation = {
	available: true,
	engine_name: "Stockfish 17.1",
	depth: 16,
	score_cp: 0,
	mate: null,
	best_move: null,
	outcome: null,
};

function evaluation(changes: Partial<Evaluation>): Evaluation {
	return { ...BASE, ...changes };
}

describe("whiteShare", () => {
	it("is half for an equal position and grows with White's advantage", () => {
		expect(whiteShare(BASE, true)).toBe(0.5);
		const small = whiteShare(evaluation({ score_cp: 100 }), true);
		const large = whiteShare(evaluation({ score_cp: 500 }), true);
		expect(small).toBeGreaterThan(0.5);
		expect(large).toBeGreaterThan(small);
		expect(large).toBeLessThan(1);
		expect(whiteShare(evaluation({ score_cp: -100 }), true)).toBeCloseTo(1 - small);
	});

	it("fills the bar for a mate and for a finished game", () => {
		expect(whiteShare(evaluation({ score_cp: null, mate: 3 }), true)).toBe(1);
		expect(whiteShare(evaluation({ score_cp: null, mate: -2 }), false)).toBe(0);
		// White to move and checkmated: Black has won.
		expect(whiteShare(evaluation({ score_cp: null, outcome: "checkmate" }), true)).toBe(0);
		expect(whiteShare(evaluation({ score_cp: null, outcome: "stalemate" }), true)).toBe(0.5);
	});
});

describe("formatEvaluation", () => {
	it.each([
		[{ score_cp: 40 }, "+0.4"],
		[{ score_cp: -130 }, "−1.3"],
		[{ score_cp: 3 }, "0.0"],
		[{ score_cp: null, mate: 2 }, "M2"],
		[{ score_cp: null, mate: -4 }, "−M4"],
		[{ score_cp: null, outcome: "draw" as const }, "½–½"],
	])("formats %j as %s", (changes, expected) => {
		expect(formatEvaluation(evaluation(changes), true)).toBe(expected);
	});

	it("names the winner of a checkmate", () => {
		expect(formatEvaluation(evaluation({ outcome: "checkmate" }), false)).toBe("1–0");
	});
});

describe("describeEvaluation", () => {
	it("says who is better in words", () => {
		expect(describeEvaluation(evaluation({ score_cp: 150 }), true)).toBe(
			"White is better, +1.5",
		);
		expect(describeEvaluation(evaluation({ score_cp: -150 }), true)).toBe(
			"Black is better, −1.5",
		);
		expect(describeEvaluation(evaluation({ score_cp: 10 }), true)).toBe("About equal, +0.1");
		expect(describeEvaluation(evaluation({ score_cp: null, mate: -3 }), true)).toBe(
			"Black has a forced mate in 3",
		);
	});
});
