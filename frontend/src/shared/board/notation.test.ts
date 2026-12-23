import { describe, expect, it } from "vitest";

import { numberMoves, parseBold, parseNotation, resolveNotation, type RichToken } from "./notation";

type MoveToken = Extract<RichToken, { kind: "move" }>;

function moves(text: string): MoveToken[] {
	return parseNotation(text).filter((token): token is MoveToken => token.kind === "move");
}

const START = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
const LINE = {
	startPly: 1,
	moves: [
		{ uci: "e2e4", san: "e4" },
		{ uci: "e7e5", san: "e5" },
		{ uci: "g1f3", san: "Nf3" },
		{ uci: "b8c6", san: "Nc6" },
		{ uci: "f1c4", san: "Bc4" },
		{ uci: "f8c5", san: "Bc5" },
		{ uci: "c2c3", san: "c3" },
	],
};

describe("parseNotation", () => {
	it("finds numbered, black and bare moves, keeping the text between them", () => {
		const tokens = parseNotation("After 4.c3 Black plays 4...Nf6, or ...d6 and later O-O.");
		expect(tokens.map((token) => token.text)).toEqual([
			"After ",
			"4.c3",
			" Black plays ",
			"4...Nf6",
			", or ",
			"...d6",
			" and later ",
			"O-O",
			".",
		]);
		expect(moves("4...Nf6")[0]).toMatchObject({ number: 4, black: true, san: "Nf6" });
		expect(moves("...d6")[0]).toMatchObject({ number: undefined, black: true, san: "d6" });
		expect(moves("4.c3")[0]).toMatchObject({ number: 4, black: false, san: "c3" });
	});

	it("reads checks, captures and squares", () => {
		expect(moves("5.Nxe5+")[0]).toMatchObject({ san: "Nxe5", text: "5.Nxe5+" });
		expect(moves("the e5-pawn")[0]).toMatchObject({ san: "e5", square: true });
	});

	it.each(["C50 Italian Game", "In 2026, Black", "a bad idea", "Ba", "e44"])(
		"ignores %j",
		(text) => {
			expect(moves(text)).toEqual([]);
		},
	);
});

describe("parseBold", () => {
	it("splits **bold** parts", () => {
		expect(parseBold("a **strong** centre")).toEqual([
			{ bold: false, text: "a " },
			{ bold: true, text: "strong" },
			{ bold: false, text: " centre" },
		]);
	});
});

describe("resolveNotation", () => {
	function resolve(text: string, fen = START) {
		const [token] = moves(text);
		if (!token) {
			throw new Error(`no move in ${text}`);
		}
		return resolveNotation(token, [LINE], fen);
	}

	it("finds a numbered move of the line", () => {
		expect(resolve("4.c3")).toEqual({ from: "c2", to: "c3", label: "White's move 4: c3" });
		expect(resolve("3...Bc5")).toEqual({ from: "f8", to: "c5", label: "Black's move 3: Bc5" });
	});

	it("finds a bare move by name", () => {
		expect(resolve("Nc6")).toMatchObject({ from: "b8", to: "c6" });
	});

	it("falls back to a legal move in the current position", () => {
		expect(resolve("d4")).toMatchObject({ from: "d2", to: "d4" });
	});

	it("falls back to the target square", () => {
		expect(resolve("6.Qh5+")).toEqual({ from: undefined, to: "h5", label: "Qh5 (square h5)" });
	});

	it("shows a square for 'the e5-pawn'", () => {
		expect(resolve("the e5-pawn")).toEqual({
			from: undefined,
			to: "e5",
			label: "The e5 square",
		});
	});
});

describe("numberMoves", () => {
	it("numbers moves starting with White", () => {
		expect(numberMoves(["Nc3", "Nf6", "Bb3"], `${START.slice(0, -3)}0 10`)).toBe(
			"10.Nc3 Nf6 11.Bb3",
		);
	});

	it("starts with an ellipsis when Black is to move", () => {
		const blackToMove = "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 9";
		expect(numberMoves(["Bb6", "Nc3", "d6"], blackToMove)).toBe("9...Bb6 10.Nc3 d6");
	});
});
