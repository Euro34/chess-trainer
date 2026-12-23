import { describe, expect, it } from "vitest";

import { judged, MOVES, progress, SOURCED } from "../../../test/fixtures";
import {
	boardMoves,
	initialTrainerState,
	type TrainerAction,
	type TrainerState,
	trainerReducer,
} from "./trainerState";

function run(state: TrainerState, ...actions: TrainerAction[]): TrainerState {
	return actions.reduce(trainerReducer, state);
}

const WHITE_START = initialTrainerState("giuoco-piano", false);

describe("trainerReducer", () => {
	it("starts on the user's turn for White and waits for the opponent for Black", () => {
		expect(WHITE_START.status).toBe("your-turn");
		expect(initialTrainerState("giuoco-piano", true).status).toBe("starting");
	});

	it("plays an expected move, then the opponent's reply after the delay", () => {
		const afterJudge = run(
			WHITE_START,
			{ type: "submit", move: MOVES.e4 },
			{ type: "judged", response: judged() },
		);
		expect(afterJudge.status).toBe("opponent");
		expect(afterJudge.moves).toEqual([MOVES.e4]);
		expect(afterJudge.pendingMove).toBeNull();

		const afterReply = run(afterJudge, { type: "opponent-moved" });
		expect(afterReply.status).toBe("your-turn");
		expect(afterReply.moves).toEqual([MOVES.e4, MOVES.e5]);
		expect(afterReply.linePly).toBe(2);
	});

	it("collects notes from the user's move and the reply", () => {
		const note = { ply: 1, text: "Centre.", provenance: SOURCED };
		const replyNote = { ply: 2, text: "Mirror.", provenance: SOURCED };
		const state = run(
			WHITE_START,
			{ type: "submit", move: MOVES.e4 },
			{
				type: "judged",
				response: judged({
					note,
					progress: progress({ opponent_reply: { move: MOVES.e5, note: replyNote } }),
				}),
			},
			{ type: "opponent-moved" },
		);
		expect(state.notes).toEqual([note, replyNote]);
	});

	it("completes when the line ends on the user's move", () => {
		const state = run(
			WHITE_START,
			{ type: "submit", move: MOVES.e4 },
			{
				type: "judged",
				response: judged({
					progress: progress({ line_complete: true, line_ply: 1, opponent_reply: null }),
				}),
			},
		);
		expect(state.status).toBe("complete");
	});

	it("shows feedback for a mistake, counts it and takes the move back", () => {
		const mistake = judged({
			result: "engine_mistake",
			counts_as_mistake: true,
			move: MOVES.Qh5,
			progress: null,
		});
		const shown = run(
			WHITE_START,
			{ type: "submit", move: MOVES.Qh5 },
			{ type: "judged", response: mistake },
		);
		expect(shown.status).toBe("feedback");
		expect(shown.mistakes).toBe(1);
		expect(boardMoves(shown)).toEqual(["d1h5"]);

		const back = run(shown, { type: "take-back" });
		expect(back.status).toBe("your-turn");
		expect(back.moves).toEqual([]);
		expect(back.mistakes).toBe(1);
		expect(boardMoves(back)).toEqual([]);
	});

	it("does not count results that are not mistakes", () => {
		const state = run(
			WHITE_START,
			{ type: "submit", move: MOVES.d4 },
			{
				type: "judged",
				response: judged({ result: "unknown", move: MOVES.d4, progress: null }),
			},
		);
		expect(state.mistakes).toBe(0);
	});

	it("shows a refutation on the board without accepting it", () => {
		const mistake = judged({
			result: "known_mistake",
			counts_as_mistake: true,
			move: MOVES.Qh5,
			mistake: {
				title: "Early queen",
				reason: "Chased.",
				refutation: [MOVES.Nc6],
				provenance: SOURCED,
			},
			progress: null,
		});
		const state = run(
			WHITE_START,
			{ type: "submit", move: MOVES.Qh5 },
			{ type: "judged", response: mistake },
			{ type: "show-preview" },
		);
		expect(boardMoves(state)).toEqual(["d1h5", "b8c6"]);
		expect(boardMoves(run(state, { type: "take-back" }))).toEqual([]);
	});

	it("continues into a side line with the progress the judge already sent", () => {
		const sideLine = judged({
			result: "side_line",
			move: MOVES.d4,
			side_line: { id: "queens-pawn", name: "Queen's Pawn" },
			progress: progress({
				line_id: "queens-pawn",
				opponent_reply: { move: { uci: "d7d5", san: "d5" }, note: null },
			}),
		});
		const state = run(
			WHITE_START,
			{ type: "submit", move: MOVES.d4 },
			{ type: "judged", response: sideLine },
			{ type: "continue-there" },
		);
		expect(state.lineId).toBe("queens-pawn");
		expect(state.moves).toEqual([MOVES.d4]);
		expect(state.status).toBe("opponent");
	});

	it("ignores Continue there when the judge did not allow it", () => {
		const review = judged({ result: "side_line", continue_allowed: false, progress: null });
		const state = run(
			WHITE_START,
			{ type: "submit", move: MOVES.d4 },
			{ type: "judged", response: review },
			{ type: "continue-there" },
		);
		expect(state.status).toBe("feedback");
		expect(state.lineId).toBe("giuoco-piano");
	});

	it("counts a hint, and showing the move fails the attempt", () => {
		const hinted = run(WHITE_START, { type: "hint" });
		expect(hinted.hintLevel).toBe(1);
		expect(hinted.hintsUsed).toBe(1);
		expect(hinted.failed).toBe(false);

		const shown = run(hinted, { type: "hint" }, { type: "hint" });
		expect(shown.hintLevel).toBe(2);
		expect(shown.failed).toBe(true);
	});

	it("resets the hint after the next accepted move", () => {
		const state = run(
			WHITE_START,
			{ type: "hint" },
			{ type: "submit", move: MOVES.e4 },
			{ type: "judged", response: judged() },
			{ type: "opponent-moved" },
		);
		expect(state.hintLevel).toBe(0);
		expect(state.hintsUsed).toBe(1);
	});

	it("ignores moves while it is not the user's turn", () => {
		const judging = run(WHITE_START, { type: "submit", move: MOVES.e4 });
		expect(run(judging, { type: "submit", move: MOVES.d4 }).pendingMove).toEqual(MOVES.e4);
	});

	it("shows an error and allows taking the move back", () => {
		const state = run(
			WHITE_START,
			{ type: "submit", move: MOVES.e4 },
			{ type: "failed", message: "The server could not be reached." },
		);
		expect(state.status).toBe("error");
		expect(run(state, { type: "take-back" }).status).toBe("your-turn");
	});

	it("counts restarts so each finished attempt is recorded once", () => {
		const restarted = run(WHITE_START, {
			type: "restart",
			lineId: "giuoco-piano",
			opponentStarts: false,
		});
		expect(WHITE_START.attempt).toBe(0);
		expect(restarted.attempt).toBe(1);
	});

	it("follows the line and the candidates the server sends (mixed practice)", () => {
		const next = run(
			WHITE_START,
			{ type: "submit", move: MOVES.e4 },
			{
				type: "judged",
				response: judged({
					progress: progress({
						line_id: "two-knights",
						candidate_line_ids: ["two-knights"],
					}),
				}),
			},
		);
		expect(next.lineId).toBe("two-knights");
		expect(next.candidates).toEqual(["two-knights"]);
	});
});
