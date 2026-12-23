import { describe, expect, it } from "vitest";

import { judged, MOVES, SOURCED } from "../../../test/fixtures";
import type { EngineOut, JudgeResult } from "../api";
import { describeEngine, feedbackMessage, formatPawns } from "./feedback";

const ENGINE: EngineOut = {
	engine_name: "Stockfish 17.1",
	depth: 18,
	best_move: MOVES.Nf3,
	best_score_cp: 40,
	best_mate: null,
	move_score_cp: -120,
	move_mate: null,
	loss_cp: 160,
	reply: MOVES.Nc6,
};

describe("formatPawns", () => {
	it("signs evaluations with a real minus sign", () => {
		expect(formatPawns(40)).toBe("+0.4");
		expect(formatPawns(-120)).toBe("−1.2");
		expect(formatPawns(0)).toBe("0.0");
	});
});

describe("describeEngine", () => {
	it("states the evaluation change and names the engine", () => {
		expect(describeEngine(ENGINE)).toBe(
			"About 1.6 pawns worse than Nf3: the evaluation goes from +0.4 to −1.2 for you (Stockfish 17.1, depth 18).",
		);
	});

	it("reports a forced mate against the user", () => {
		expect(describeEngine({ ...ENGINE, move_mate: -2 })).toContain("forced mate in 2");
	});

	it("reports a missed forced mate", () => {
		expect(describeEngine({ ...ENGINE, best_mate: 3 })).toContain(
			"Nf3 would have forced mate in 3",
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

	it.each(results)("gives %s a symbol and a title", (result) => {
		const message = feedbackMessage(judged({ result, ...lineMove }));
		expect(message.symbol).not.toBe("");
		expect(message.title).not.toBe("");
	});

	it("uses the agreed move-order wording", () => {
		const message = feedbackMessage(
			judged({ result: "move_order", move: MOVES.d4, ...lineMove }),
		);
		expect(message.title).toBe("Right idea, but this line plays Nf3 first");
	});

	it("never calls an unknown move wrong", () => {
		const message = feedbackMessage(judged({ result: "unknown", move: MOVES.d4, ...lineMove }));
		expect(message.title).toBe("Not covered by this course");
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
		expect(message.body).toContain("In review, take back");
	});

	it("adds the engine verdict to a costly named opening", () => {
		const message = feedbackMessage(
			judged({
				result: "other_opening",
				other_opening: {
					name: "Wayward Queen Attack",
					eco: "C20",
					course_id: null,
					line_id: null,
				},
				engine: ENGINE,
				...lineMove,
			}),
		);
		expect(message.body).toContain("Wayward Queen Attack");
		expect(message.body).toContain("pawns worse than Nf3");
	});
});
