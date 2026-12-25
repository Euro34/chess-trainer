import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import {
	attemptOut,
	COURSE,
	HEALTHY,
	itemProgress,
	judged,
	LINE,
	MOVES,
	progress,
	SETTINGS,
	SOURCED,
} from "../../test/fixtures";
import { type ApiHandler, mockApi } from "../../test/mockApi";
import { renderRoute } from "../../test/renderRoute";
import type { JudgeMoveRequest } from "./api";

const TRAIN_URL = "/openings/italian-test/train/giuoco-piano";

/** The engine's view of any position: White slightly better. */
const EVALUATION = {
	available: true,
	engine_name: "Stockfish 17.1",
	depth: 16,
	score_cp: 120,
	mate: null,
	best_move: null,
	outcome: null,
};

/** The engine's three best continuations from where the fixture line ends. */
const TOP_LINES = {
	available: true,
	engine_name: "Stockfish 17.1",
	depth: 15,
	outcome: null,
	lines: [
		{
			score_cp: 40,
			mate: null,
			moves: [
				{ uci: "b8c6", san: "Nc6" },
				{ uci: "f1b5", san: "Bb5" },
			],
		},
		{ score_cp: 48, mate: null, moves: [{ uci: "d7d6", san: "d6" }] },
		{ score_cp: -10, mate: null, moves: [{ uci: "g8f6", san: "Nf6" }] },
	],
};

function api(judge: ApiHandler, extra: Record<string, ApiHandler> = {}) {
	return mockApi({
		"GET /api/health": () => HEALTHY,
		"POST /api/analysis/evaluate": () => EVALUATION,
		"POST /api/analysis/top-lines": () => TOP_LINES,
		"GET /api/settings": () => SETTINGS,
		"POST /api/progress/attempts": (body) => ({
			attempt: attemptOut({ mode: (body as { mode: "practice" }).mode }),
			progress: itemProgress({
				status: "learning",
				learned: false,
				due: new Date(Date.now() + 10 * 60_000).toISOString(),
			}),
		}),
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
			costly: true,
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
		expect(await screen.findByText(/shown by the green arrow/)).toHaveTextContent("Play e4");
		expect(screen.getByRole("link", { name: "Back to Italian Game (test)" })).toHaveAttribute(
			"href",
			"/openings/italian-test",
		);
	});

	it("always shows the engine's evaluation next to the board", async () => {
		const { calls } = api(followLine);
		renderRoute(`${TRAIN_URL}?mode=learn`);
		expect(
			await screen.findByRole("img", { name: "Engine evaluation: White is better, +1.2" }),
		).toBeInTheDocument();
		expect(calls.find((call) => call.route === "POST /api/analysis/evaluate")?.body).toEqual({
			fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1",
		});
	});

	it("says when there is no engine for the evaluation bar", async () => {
		api(followLine, {
			"POST /api/analysis/evaluate": () => ({
				...EVALUATION,
				available: false,
				engine_name: null,
				depth: null,
				score_cp: null,
			}),
		});
		renderRoute(`${TRAIN_URL}?mode=learn`);
		expect(
			await screen.findByRole("img", { name: "Engine evaluation is not available" }),
		).toBeInTheDocument();
	});

	it("plays a line to the end and explains it", async () => {
		const { calls } = api(followLine);
		renderRoute(`${TRAIN_URL}?mode=practice`);

		await typeMove("e4");
		expect(await within(moveList()).findByText("e5")).toBeInTheDocument();

		await typeMove("Nf3");
		expect(
			await screen.findByRole("heading", { name: "Line complete: Giuoco Piano" }),
		).toBeInTheDocument();
		const result = screen.getByRole("list", { name: "Result" });
		expect(result).toHaveTextContent("0mistakes");
		expect(result).toHaveTextContent("Learned");
		expect(screen.getByText("White develops quickly.")).toBeInTheDocument();
		const engineLines = await screen.findByRole("article", {
			name: "Engine's top continuations",
		});
		const continuations = within(engineLines).getAllByRole("listitem");
		expect(continuations.map((item) => item.textContent)).toEqual([
			"+0.42...Nc6 3.Bb5",
			"+0.52...d6",
			"−0.12...Nf6",
		]);
		expect(within(engineLines).getByText(/not opening theory/)).toBeInTheDocument();
		expect(screen.queryByText(/is the engine's choice/)).toBeNull();
		expect(screen.getAllByText("AI-written").length).toBeGreaterThan(0);
		expect(screen.getByRole("link", { name: "Next: Two Knights" })).toHaveAttribute(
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

	it("says when the line's last move is the engine's choice", async () => {
		const engineLine = {
			...LINE,
			move_sources: [
				{ ...LINE.move_sources[0], up_to_ply: 2 },
				{
					source_id: "stockfish",
					source_name: "Stockfish (engine choice)",
					locator: "best move",
					up_to_ply: 3,
					engine_choice: true,
				},
			],
		};
		api(followLine, {
			"GET /api/openings/courses/italian-test/lines/giuoco-piano": () => engineLine,
		});
		renderRoute(`${TRAIN_URL}?mode=practice`);
		await typeMove("e4");
		await within(moveList()).findByText("e5");
		await typeMove("Nf3");
		await screen.findByRole("heading", { name: /Line complete/ });
		expect(screen.getByText(/is the engine's choice/)).toHaveTextContent(
			"The final move, Nf3, is the engine's choice",
		);
	});

	it("explains a mistake, counts it, and lets the move be taken back", async () => {
		api(followLine);
		renderRoute(`${TRAIN_URL}?mode=practice`);
		await typeMove("e4");
		await within(moveList()).findByText("e5");

		await typeMove("Qh5");
		const feedback = await screen.findByRole("region", { name: "Qh5 is a mistake" });
		expect(feedback).toHaveTextContent("It gives away about 0.6 pawns compared with Nf3.");
		expect(within(feedback).getByText("Counts as a mistake")).toBeInTheDocument();
		const engine = within(feedback).getByLabelText("Engine evaluation");
		expect(engine).toHaveTextContent("Your move Qh5−0.3for you");
		expect(engine).toHaveTextContent("Best Nf3+0.4for you");
		expect(engine).toHaveTextContent("Costs 0.6 pawns");
		expect(within(moveList()).getByText("Qh5 (?)")).toBeInTheDocument();

		const user = userEvent.setup();
		expect(within(feedback).getByText("Engine's reply:")).toBeInTheDocument();
		await user.click(screen.getByRole("button", { name: "Play it on the board" }));
		expect(screen.queryByRole("button", { name: "Play it on the board" })).toBeNull();
		await user.click(screen.getByRole("button", { name: "Take back" }));
		expect(within(moveList()).queryByText("Qh5 (?)")).not.toBeInTheDocument();
		expect(screen.getByText("mistakes", { exact: false })).toHaveTextContent("1 mistakes");
		expect(screen.getByText("Your move.")).toBeInTheDocument();
	});

	it("shows a move named in the text on the board while it is hovered", async () => {
		api(followLine);
		renderRoute(`${TRAIN_URL}?mode=practice`);
		await typeMove("e4");
		await within(moveList()).findByText("e5");
		await typeMove("Qh5");
		const feedback = await screen.findByRole("region", { name: "Qh5 is a mistake" });
		const [nf3] = within(feedback).getAllByText("Nf3", { selector: ".notation" });
		if (!nf3) {
			throw new Error("Nf3 is not shown as notation");
		}
		const board = () => screen.getByRole("group", { name: /^Chess board/ });

		const user = userEvent.setup();
		await user.hover(nf3);
		expect(board()).toHaveAccessibleName(/Highlighted: White's move 2: Nf3\./);
		await user.unhover(nf3);
		expect(board()).not.toHaveAccessibleName(/Highlighted/);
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

	it("counts the analysis as help in practice, but not in Learn", async () => {
		const { calls } = api(followLine);
		const user = userEvent.setup();
		const { unmount } = renderRoute(`${TRAIN_URL}?mode=learn`);
		await user.click(await screen.findByRole("button", { name: "Analyse" }));
		expect(screen.getByRole("heading", { name: "Analysis" })).toBeVisible();
		unmount();

		renderRoute(`${TRAIN_URL}?mode=practice`);
		await user.click(await screen.findByRole("button", { name: "Analyse" }));
		expect(screen.getByText(/count as not yet learned/)).toBeVisible();
		await user.click(screen.getByRole("button", { name: "Analyse anyway" }));
		await user.click(screen.getByRole("button", { name: /Back to training/ }));
		await typeMove("e4");
		await typeMove("Nf3");
		await screen.findByText("Line complete.");
		const saved = calls.find((call) => call.route === "POST /api/progress/attempts");
		expect(saved?.body).toMatchObject({ mode: "practice", failed: true });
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
		expect(
			screen.getAllByRole("link", { name: new RegExp(`Source: ${SOURCED.source_name}`) })
				.length,
		).toBeGreaterThan(0);
	});

	it("reports an unknown line", async () => {
		api(followLine);
		renderRoute("/openings/italian-test/train/nope");
		expect(await screen.findByText("This line does not exist.")).toBeInTheDocument();
	});

	it("records the finished attempt and says when the line comes back", async () => {
		const { calls } = api(followLine);
		renderRoute(`${TRAIN_URL}?mode=practice`);
		await typeMove("e4");
		await within(moveList()).findByText("e5");
		await typeMove("Nf3");

		expect(await screen.findByText(/Next review/)).toHaveTextContent(
			"Saved. Next review in 10 minutes.",
		);
		const recorded = calls.filter((call) => call.route === "POST /api/progress/attempts");
		expect(recorded.map((call) => call.body)).toEqual([
			{
				item_type: "opening_line",
				item_id: "italian-test/giuoco-piano",
				mode: "practice",
				mistakes: 0,
				hints_used: 0,
				failed: false,
			},
		]);
	});

	it("offers to retry when the attempt cannot be saved", async () => {
		api(followLine, {
			"POST /api/progress/attempts": () => ({
				status: 500,
				body: { error: { code: "internal_error", message: "Boom" } },
			}),
		});
		renderRoute(`${TRAIN_URL}?mode=practice`);
		await typeMove("e4");
		await within(moveList()).findByText("e5");
		await typeMove("Nf3");
		expect(await screen.findByText(/could not be saved/)).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
	});

	it("marks review mode and leaves out the mode switch", async () => {
		api(followLine, {
			"GET /api/progress/review-queue": () => ({ items: [], next_due_at: null }),
		});
		renderRoute(`${TRAIN_URL}?mode=review`);
		expect(await screen.findByText("Review", { selector: ".badge" })).toBeInTheDocument();
		expect(screen.queryByRole("navigation", { name: "Training mode" })).toBeNull();
	});

	it("runs mixed practice over the whole course", async () => {
		const { calls } = api(followLine);
		renderRoute("/openings/italian-test/mixed");
		expect(
			await screen.findByRole("heading", { level: 2, name: "Mixed practice" }),
		).toBeInTheDocument();
		expect(screen.getByText(/Any line of the course can come up/)).toHaveTextContent("2 lines");
		await typeMove("e4");
		await within(moveList()).findByText("e5");
		const judge = calls.find((call) => call.route === "POST /api/openings/judge-move");
		expect((judge?.body as JudgeMoveRequest).mode).toBe("mixed");
		expect(screen.getByRole("list", { name: "Possible lines" })).toHaveTextContent(
			"Giuoco Piano",
		);
	});

	it("views a line without playing it: opens at the end and steps through the moves", async () => {
		const { calls } = api(followLine);
		renderRoute(`${TRAIN_URL}?mode=view`);

		expect(await screen.findByRole("heading", { name: "View line" })).toBeInTheDocument();
		expect(
			await screen.findByText(/After White's move 2: Nf3\. End of the line\./),
		).toBeInTheDocument();
		expect(screen.getByText("White develops quickly.")).toBeInTheDocument();
		expect(
			await screen.findByRole("article", { name: "Engine's top continuations" }),
		).toBeInTheDocument();
		expect(screen.getByRole("link", { name: "View" })).toHaveAttribute("aria-current", "page");

		const user = userEvent.setup();
		await user.click(screen.getByRole("button", { name: "Previous move" }));
		expect(screen.getByText(/After Black's move 1: e5\./)).toBeInTheDocument();
		expect(screen.queryByText("White develops quickly.")).toBeNull();

		await user.keyboard("{Home}");
		expect(screen.getByText(/Start position\./)).toBeInTheDocument();
		await user.keyboard("{ArrowRight}{ArrowRight}{ArrowRight}");
		// The note on 2.Nf3 is shown at that move.
		expect(screen.getByRole("heading", { name: "Note on White's move 2" })).toBeInTheDocument();

		await user.click(screen.getByRole("button", { name: "e4" }));
		expect(screen.getByText(/After White's move 1: e4\./)).toBeInTheDocument();
		await user.click(screen.getByRole("button", { name: "Skip to the end" }));
		expect(screen.getByText("White develops quickly.")).toBeInTheDocument();

		// Viewing records no attempt and asks the backend to judge nothing.
		expect(calls.some((call) => call.route === "POST /api/progress/attempts")).toBe(false);
		expect(calls.some((call) => call.route === "POST /api/openings/judge-move")).toBe(false);
	});
});
