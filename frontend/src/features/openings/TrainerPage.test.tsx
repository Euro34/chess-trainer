import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { COURSE, HEALTHY, judged, LINE, MOVES, progress, SOURCED } from "../../test/fixtures";
import { type ApiHandler, mockApi } from "../../test/mockApi";
import { renderRoute } from "../../test/renderRoute";
import type { JudgeMoveRequest } from "./api";

const TRAIN_URL = "/openings/italian-test/train/giuoco-piano";

function api(judge: ApiHandler, extra: Record<string, ApiHandler> = {}) {
	return mockApi({
		"GET /api/health": () => HEALTHY,
		"GET /api/openings/courses/italian-test": () => COURSE,
		"GET /api/openings/courses/italian-test/lines/giuoco-piano": () => LINE,
		"POST /api/openings/judge-move": judge,
		...extra,
	});
}

/** A judge that follows the fixture line: 1.e4 (reply e5), then 2.Nf3 ends the line. */
const followLine: ApiHandler = (body) => {
	const request = body as JudgeMoveRequest;
	if (request.move === "e2e4") {
		return judged();
	}
	if (request.move === "g1f3") {
		return judged({
			move: MOVES.Nf3,
			note: LINE.notes[0] ?? null,
			progress: progress({ line_ply: 3, line_complete: true, opponent_reply: null }),
		});
	}
	return judged({
		result: "engine_mistake",
		counts_as_mistake: true,
		move: MOVES.Qh5,
		expected_move: MOVES.Nf3,
		progress: null,
		engine: {
			engine_name: "Stockfish 17.1",
			depth: 17,
			best_move: MOVES.Nf3,
			best_score_cp: 36,
			best_mate: null,
			move_score_cp: -27,
			move_mate: null,
			loss_cp: 63,
			reply: MOVES.Nc6,
		},
	});
};

async function typeMove(text: string) {
	const user = userEvent.setup();
	const input = await screen.findByLabelText("Type a move");
	await screen.findByText("Your move.");
	await user.clear(input);
	await user.type(input, `${text}{Enter}`);
}

function moveList() {
	return screen.getByRole("list", { name: "Moves played" });
}

describe("TrainerPage", () => {
	it("shows the line name, mode and the expected move in Learn mode", async () => {
		api(followLine);
		renderRoute(`${TRAIN_URL}?mode=learn`);
		expect(await screen.findByRole("heading", { name: "Giuoco Piano" })).toBeInTheDocument();
		expect(screen.getByRole("link", { name: "Learn" })).toHaveAttribute("aria-current", "page");
		expect(await screen.findByText(/shown by the arrow/)).toHaveTextContent("Play e4");
	});

	it("plays a line to the end and explains it", async () => {
		const { calls } = api(followLine);
		renderRoute(`${TRAIN_URL}?mode=practice`);

		await typeMove("e4");
		expect(await within(moveList()).findByText("e5")).toBeInTheDocument();

		await typeMove("Nf3");
		expect(
			await screen.findByRole("heading", { name: /Line complete: Giuoco Piano/ }),
		).toBeInTheDocument();
		expect(screen.getByText("Finished with no mistakes.")).toBeInTheDocument();
		expect(screen.getByText("White develops quickly.")).toBeInTheDocument();
		expect(screen.getAllByText("AI-written, not from a source").length).toBeGreaterThan(0);
		expect(screen.getByRole("link", { name: "Next line: Two Knights" })).toHaveAttribute(
			"href",
			"/openings/italian-test/train/two-knights?mode=practice",
		);

		// Every judging request carries the whole game so far (the API is stateless).
		const judgeBodies = calls.filter((call) => call.route === "POST /api/openings/judge-move");
		expect(judgeBodies.map((call) => (call.body as JudgeMoveRequest).moves)).toEqual([
			[],
			["e2e4", "e7e5"],
		]);
	});

	it("explains a mistake, counts it, and lets the move be taken back", async () => {
		api(followLine);
		renderRoute(`${TRAIN_URL}?mode=practice`);
		await typeMove("e4");
		await within(moveList()).findByText("e5");

		await typeMove("Qh5");
		expect(await screen.findByText("Qh5 is a mistake")).toBeInTheDocument();
		expect(screen.getByText(/About 0.6 pawns worse than Nf3/)).toBeInTheDocument();
		expect(screen.getByText("Counted as a mistake.")).toBeInTheDocument();
		expect(within(moveList()).getByText("Qh5 (?)")).toBeInTheDocument();

		const user = userEvent.setup();
		await user.click(screen.getByRole("button", { name: "Show the engine's reply (Nc6)" }));
		await user.click(screen.getByRole("button", { name: "Take back" }));
		expect(within(moveList()).queryByText("Qh5 (?)")).not.toBeInTheDocument();
		expect(screen.getByText("Mistakes: 1")).toBeInTheDocument();
		expect(screen.getByText("Your move.")).toBeInTheDocument();
	});

	it("offers a hint, then the move, in practice", async () => {
		api(followLine);
		renderRoute(`${TRAIN_URL}?mode=practice`);
		const user = userEvent.setup();
		await user.click(await screen.findByRole("button", { name: "Hint" }));
		expect(screen.getByText(/piece to move is marked/)).toBeInTheDocument();
		await user.click(screen.getByRole("button", { name: "Show the move" }));
		expect(screen.getByText(/This attempt now counts as not yet learned/)).toHaveTextContent(
			"The move is e4",
		);
	});

	it("rejects an illegal typed move without asking the server", async () => {
		const { calls } = api(followLine);
		renderRoute(`${TRAIN_URL}?mode=practice`);
		await typeMove("e5");
		expect(await screen.findByRole("alert")).toHaveTextContent(
			'"e5" is not a legal move here.',
		);
		expect(calls.some((call) => call.route === "POST /api/openings/judge-move")).toBe(false);
	});

	it("lets the opponent move first when the user plays Black", async () => {
		const blackLine = { ...LINE, side: "black" as const };
		api(followLine, {
			"GET /api/openings/courses/italian-test/lines/giuoco-piano": () => blackLine,
			"POST /api/openings/opponent-move": () =>
				progress({ line_ply: 1, opponent_reply: { move: MOVES.e4, note: null } }),
		});
		renderRoute(`${TRAIN_URL}?mode=practice`);
		expect(
			await within(await screen.findByRole("list", { name: "Moves played" })).findByText(
				"e4",
			),
		).toBeInTheDocument();
		expect(await screen.findByText("Your move.")).toBeInTheDocument();
	});

	it("shows the note of a move with its source", async () => {
		api(followLine);
		renderRoute(`${TRAIN_URL}?mode=practice`);
		await typeMove("e4");
		await within(moveList()).findByText("e5");
		await typeMove("Nf3");
		await screen.findByRole("heading", { name: /Line complete/ });
		// The note is replaced by the summary at the end; the source label is still shown.
		expect(screen.getAllByRole("link", { name: SOURCED.source_name }).length).toBeGreaterThan(
			0,
		);
	});

	it("reports an unknown line", async () => {
		api(followLine);
		renderRoute("/openings/italian-test/train/nope");
		expect(await screen.findByText("This line does not exist.")).toBeInTheDocument();
	});
});
