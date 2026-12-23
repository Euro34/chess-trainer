import { describe, expect, it } from "vitest";

import { needsPromotion, parseTypedMove, replayUci, sanOfUci } from "./chess";

const START = replayUci([]).fen();
const AFTER_E4_E5 = replayUci(["e2e4", "e7e5"]).fen();
const CASTLE_READY = replayUci(["e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "f8c5"]).fen();
// White pawn on g7, ready to promote on h8 (capture) or g8.
const PROMOTION = "rnbqkb1r/ppppppPp/8/8/8/8/PPPPPP1P/RNBQKBNR w KQkq - 0 1";

describe("parseTypedMove", () => {
	it.each([
		["e4", "e2e4"],
		["Nf3", "g1f3"],
		["g1f3", "g1f3"],
		["  e2e4 ", "e2e4"],
	])("reads %s", (typed, uci) => {
		expect(parseTypedMove(START, typed)).toBe(uci);
	});

	it("reads castling written with letters or zeros", () => {
		expect(parseTypedMove(CASTLE_READY, "O-O")).toBe("e1g1");
		expect(parseTypedMove(CASTLE_READY, "0-0")).toBe("e1g1");
	});

	it.each(["", "e5", "Ke2x", "e2e5", "hello"])("rejects %j", (typed) => {
		expect(parseTypedMove(START, typed)).toBeUndefined();
	});

	it("needs the side to move", () => {
		expect(parseTypedMove(AFTER_E4_E5, "e5")).toBeUndefined();
		expect(parseTypedMove(AFTER_E4_E5, "Nf3")).toBe("g1f3");
	});
});

describe("board helpers", () => {
	it("replays UCI moves and rejects illegal ones", () => {
		expect(replayUci(["e2e4"]).turn()).toBe("b");
		expect(() => replayUci(["e2e5"])).toThrow();
	});

	it("names moves", () => {
		expect(sanOfUci(START, "g1f3")).toBe("Nf3");
		expect(sanOfUci(START, "g1g3")).toBeUndefined();
	});

	it("knows when a promotion piece must be chosen", () => {
		expect(needsPromotion(PROMOTION, "g7", "h8")).toBe(true);
		expect(needsPromotion(START, "e2", "e4")).toBe(false);
	});
});
