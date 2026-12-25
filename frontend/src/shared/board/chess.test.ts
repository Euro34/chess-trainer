import { describe, expect, it } from "vitest";

import {
	checkedKing,
	needsPromotion,
	parseTypedMove,
	pieceColor,
	premoveTargets,
	replayUci,
	sanOfUci,
	withPieceMoved,
} from "./chess";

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

describe("premoves", () => {
	it.each([
		["g1", ["e2", "f3", "h3"]],
		["e2", ["d3", "e3", "e4", "f3"]],
		// Castling can be prepared before the squares are free.
		["e1", ["c1", "d1", "d2", "e2", "f1", "f2", "g1"]],
	])("offers every square the piece on %s could reach", (square, expected) => {
		expect(premoveTargets(START, square).sort()).toEqual(expected);
	});

	it("sees through other pieces and moves black pawns down the board", () => {
		expect(premoveTargets(START, "f1")).toContain("b5");
		expect(premoveTargets(START, "a1")).toContain("a8");
		expect(premoveTargets(START, "d1")).toHaveLength(21);
		expect(premoveTargets(START, "e7").sort()).toEqual(["d6", "e5", "e6", "f6"]);
		expect(premoveTargets(START, "e4")).toEqual([]);
	});

	it("draws the piece on its new square", () => {
		const fen = withPieceMoved(START, "g1", "f3");
		expect(pieceColor(fen, "g1")).toBeUndefined();
		expect(pieceColor(fen, "f3")).toBe("w");
	});
});

describe("checkedKing", () => {
	it("finds the king that is in check", () => {
		expect(checkedKing(START)).toBeUndefined();
		expect(checkedKing(replayUci(["e2e4", "f7f6", "d1h5"]).fen())).toBe("e8");
	});
});
