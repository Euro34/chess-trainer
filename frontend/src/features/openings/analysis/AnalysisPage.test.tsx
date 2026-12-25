import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { AI, COURSE, HEALTHY, MOVES, SETTINGS } from "../../../test/fixtures";
import { type ApiHandler, mockApi } from "../../../test/mockApi";
import { renderRoute } from "../../../test/renderRoute";
import type { AnalysisRequest, PositionTheory, ReviewedMove } from "../api";

const THEORY: PositionTheory = {
	opening: {
		name: "King's Pawn Game",
		eco: "C20",
		course_id: null,
		course_name: null,
		line_id: null,
		course_match: null,
	},
	moves: [
		{ move: MOVES.e4, courses: [{ id: COURSE.id, name: COURSE.name }], opening: null },
		{ move: MOVES.Nf3, courses: [], opening: "King's Pawn Game" },
	],
	notes: [
		{
			course: { id: COURSE.id, name: COURSE.name },
			note: { text: "It opens lines.", provenance: AI },
		},
	],
	trap: null,
};

const CHECKED: ReviewedMove = {
	ply: 1,
	move: MOVES.e4,
	by_user: true,
	verdict: "inaccuracy",
	theory: null,
	theory_moves: [],
	mistake: null,
	engine: {
		engine_name: "Stockfish 17.1",
		depth: 17,
		best_move: MOVES.Nf3,
		best_score_cp: 40,
		best_mate: null,
		move_score_cp: 10,
		move_mate: null,
		loss_cp: 30,
		costly: false,
		reply: null,
	},
};

function api(extra: Record<string, ApiHandler> = {}) {
	return mockApi({
		"GET /api/health": () => HEALTHY,
		"GET /api/settings": () => SETTINGS,
		"GET /api/openings/play/blocks": () => [],
		"POST /api/analysis/top-lines": () => ({
			available: true,
			engine_name: "Stockfish 17.1",
			depth: 15,
			outcome: null,
			lines: [{ score_cp: 40, mate: null, moves: [MOVES.e4, MOVES.e5, MOVES.Nf3] }],
		}),
		"POST /api/openings/analysis/theory": (body) =>
			(body as AnalysisRequest).moves.length < 3
				? THEORY
				: { ...THEORY, moves: [], notes: [] },
		"POST /api/openings/analysis/move": () => CHECKED,
		...extra,
	});
}

async function open() {
	const user = userEvent.setup();
	renderRoute("/openings/analysis");
	await screen.findByRole("heading", { name: "Analysis" });
	return user;
}

const moves = () => screen.getByRole("group", { name: "Moves and variations" });

describe("AnalysisPage", () => {
	it("moves both sides, checks each move and keeps variations", async () => {
		const { calls } = api();
		const user = await open();
		const input = screen.getByLabelText("Type a move");
		await user.type(input, "e4{Enter}");
		await user.type(input, "e5{Enter}");
		expect(moves()).toHaveTextContent("1. e4e5");
		expect(await screen.findByRole("img", { name: /Engine evaluation.*0\.4/ })).toBeVisible();
		const board = () => screen.getByLabelText(/^Analysis board\./);
		expect(board()).toHaveAccessibleName(/After Black's move 1: e5/);
		expect(await screen.findByText("Inaccuracy")).toBeVisible();
		expect(screen.getByText(/from Black's side/)).toBeVisible();

		// Another first move for Black becomes a variation, which can be removed again.
		input.blur();
		await user.keyboard("{ArrowLeft}");
		await user.type(input, "c5{Enter}");
		expect(moves()).toHaveTextContent("1. e4e5(1... c5)");
		await user.click(screen.getByRole("button", { name: "Remove from c5 on" }));
		expect(moves()).toHaveTextContent("1. e4e5");
		expect(moves()).not.toHaveTextContent("c5");
		expect(board()).toHaveAccessibleName(/After White's move 1: e4/);

		await waitFor(() => {
			const checks = calls.filter((call) => call.route.endsWith("/analysis/move"));
			expect(checks.at(-1)?.body).toEqual({ side: "white", moves: ["e2e4"] });
		});
	});

	it("shows theory and plays its moves and the engine's lines", async () => {
		api();
		const user = await open();
		const theory = await screen.findByRole("article", { name: "Theory" });
		expect(theory).toHaveTextContent("King's Pawn Game");
		expect(theory).toHaveTextContent("It opens lines.");
		await user.click(within(theory).getByRole("button", { name: "e4" }));
		expect(moves()).toHaveTextContent("1. e4");
		await user.keyboard("{Home}");

		// The engine's line is played up to the move that was pressed.
		await user.click(await screen.findByRole("button", { name: "2.Nf3" }));
		expect(moves()).toHaveTextContent("1. e4e52. Nf3");
		expect(await screen.findByText(/Neither your courses nor/)).toBeVisible();
	});

	it("does not ask the engine about positions that are only passed", async () => {
		const { calls } = api();
		const user = await open();
		await user.click(await screen.findByRole("button", { name: "2.Nf3" }));
		await user.keyboard("{ArrowLeft}{ArrowLeft}{ArrowRight}");
		await waitFor(() => {
			const asked = calls.filter((call) => call.route.endsWith("/analysis/move"));
			expect(asked.map((call) => (call.body as AnalysisRequest).moves.length)).toEqual([2]);
		});
	});

	it("blocks a reply of the opponent", async () => {
		const { calls } = api({ "POST /api/openings/play/blocks": () => ({ id: 1 }) });
		const user = await open();
		await user.click(await screen.findByRole("button", { name: "e5" }));
		await user.click(screen.getByRole("button", { name: "Don't play e5 again" }));
		const added = calls.find((call) => call.route === "POST /api/openings/play/blocks");
		expect(added?.body).toEqual({ side: "white", moves: ["e2e4"], move: "e7e5" });
	});

	it("still shows the moves when the engine is not available", async () => {
		api({
			"POST /api/analysis/top-lines": () => ({ available: false, outcome: null, lines: [] }),
			"POST /api/openings/analysis/move": () => ({
				...CHECKED,
				verdict: "unknown",
				engine: null,
			}),
		});
		const user = await open();
		await user.type(screen.getByLabelText("Type a move"), "e4{Enter}");
		expect(await screen.findByText("Not checked")).toBeVisible();
		expect(await screen.findByText("The engine is not available right now.")).toBeVisible();
	});
});
