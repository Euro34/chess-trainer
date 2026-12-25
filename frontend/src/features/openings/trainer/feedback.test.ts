import { describe, expect, it } from "vitest";

import { judged, MOVES, SOURCED } from "../../../test/fixtures";
import type { EngineOut, JudgeResult } from "../api";
import { describeEngine, feedbackMessage, formatPawns, formatScore } from "./feedback";

const ENGINE: EngineOut = {
	engine_name: "Stockfish 17.1",
	depth: 18,
	best_move: MOVES.Nf3,
	best_score_cp: 40,
	best_mate: null,
	move_score_cp: -120,
	move_mate: null,
	loss_cp: 160,
	costly: true,
	reply: MOVES.Nc6,
};

describe("formatPawns", () => {
	it("signs evaluations with a real minus sign", () => {
		expect(formatPawns(40)).toBe("+0.4");
		expect(formatPawns(-120)).toBe("−1.2");
		expect(formatPawns(0)).toBe("0.0");
	});
});

describe("formatScore", () => {
	it("shows mates from the user's side", () => {
		expect(formatScore(0, 3)).toBe("M3");
		expect(formatScore(0, -2)).toBe("−M2");
		expect(formatScore(-120, null)).toBe("−1.2");
	});
});

describe("describeEngine", () => {
	it("states how much the move gives away, in bold", () => {
		expect(describeEngine(ENGINE)).toBe("It gives away about **1.6 pawns** compared with Nf3.");
	});

	it("reports a forced mate against the user", () => {
		expect(describeEngine({ ...ENGINE, move_mate: -2 })).toContain("forced mate in 2");
	});

	it("reports a missed forced mate", () => {
		expect(describeEngine({ ...ENGINE, best_mate: 3 })).toContain(
			"Nf3 would have **forced mate in 3**",
		);
	});
});

describe("feedbackMessage", () => {
	const lineMove = { expected_move: MOVES.Nf3, progress: null };
	const results: JudgeResult[] = [
		"side_line",
		"other_opening",
		"known_mistake",
		"move_order",
		"playable",
		"engine_mistake",
		"unknown",
	];

	it.each(results)("gives %s a symbol, a label and a title", (result) => {
		const message = feedbackMessage(judged({ result, ...lineMove }));
		expect(message.symbol).not.toBe("");
		expect(message.label).not.toBe("");
		expect(message.title).not.toBe("");
	});

	it.each(results)("never writes '...' notation for %s", (result) => {
		const message = feedbackMessage(judged({ result, ...lineMove }));
		expect(`${message.title} ${message.body}`).not.toContain("...");
	});

	it("uses the agreed move-order wording", () => {
		const message = feedbackMessage(
			judged({ result: "move_order", move: MOVES.d4, ...lineMove }),
		);
		expect(message.title).toBe("Right idea, wrong order");
		expect(message.body).toBe("d4 belongs to this line, but later. Play Nf3 first.");
	});

	it("never calls an unknown move wrong", () => {
		const message = feedbackMessage(judged({ result: "unknown", move: MOVES.d4, ...lineMove }));
		expect(message.title).toBe("d4 is not covered by this course");
		expect(message.tone).toBe("neutral");
		expect(message.body).toContain("says nothing about whether it is good or bad");
	});

	it("shows the listed reason for a known mistake", () => {
		const message = feedbackMessage(
			judged({
				result: "known_mistake",
				...lineMove,
				mistake: {
					title: "Too early",
					reason: "Loses a piece.",
					refutation: [],
					provenance: SOURCED,
				},
			}),
		);
		expect(message).toMatchObject({ tone: "bad", title: "Too early", body: "Loses a piece." });
	});

	it("explains that a side line cannot be continued in review", () => {
		const message = feedbackMessage(
			judged({
				result: "side_line",
				continue_allowed: false,
				side_line: { id: "x", name: "Two Knights" },
				...lineMove,
			}),
		);
		expect(message.title).toBe("e4 leads into **Two Knights**");
		expect(message.body).toContain("in review you stay on this one");
	});

	it("names the opening a costly move leads to, but calls it a mistake", () => {
		const message = feedbackMessage(
			judged({
				result: "engine_mistake",
				other_opening: {
					course_name: null,
					course_match: null,
					name: "Wayward Queen Attack",
					eco: "C20",
					course_id: null,
					line_id: null,
				},
				engine: ENGINE,
				...lineMove,
			}),
		);
		expect(message.label).toBe("Mistake");
		expect(message.body).toMatch(/^It leads to \*\*Wayward Queen Attack\*\*\. It gives away/);
	});

	it("names the other opening in bold and leaves the numbers to the engine boxes", () => {
		const message = feedbackMessage(
			judged({
				result: "other_opening",
				other_opening: {
					course_name: null,
					course_match: null,
					name: "Wayward Queen Attack",
					eco: "C20",
					course_id: null,
					line_id: null,
				},
				engine: ENGINE,
				...lineMove,
			}),
		);
		expect(message.title).toBe("e4 leads to **Wayward Queen Attack**");
		expect(message.body).toBe(
			"This course does not cover that opening. Take back and play Nf3 to stay in this line.",
		);
	});
});
