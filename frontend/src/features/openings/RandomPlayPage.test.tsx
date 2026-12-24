import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import {
	AI,
	attemptOut,
	COURSE,
	HEALTHY,
	itemProgress,
	LINE,
	MOVES,
	SETTINGS,
	SOURCED,
} from "../../test/fixtures";
import { type ApiHandler, mockApi } from "../../test/mockApi";
import { renderRoute } from "../../test/renderRoute";
import type {
	OpeningRef,
	PlayGradeResponse,
	PlayHint,
	PlayMoveRequest,
	PlayMoveResponse,
	PlayProgress,
	PlayQuiz,
} from "./api";

const QUIZ: PlayQuiz = {
	factors: ["king-safety", "development"],
	plans: ["Trade queens.", "Develop quickly."],
};

const GRADE: PlayGradeResponse = {
	evaluation: { correct: true, band: "slightly_better", score_cp: 40, mate: null },
	factor: {
		correct: false,
		answers: ["development"],
		why: { text: "White has more pieces out.", provenance: SOURCED },
	},
	plan: {
		correct: true,
		answer: 1,
		why: { text: "Open lines help the better developed side.", provenance: AI },
	},
};

function playProgress(changes: Partial<PlayProgress> = {}): PlayProgress {
	return { opponent_reply: MOVES.e5, finished: false, line: null, quiz: null, ...changes };
}

function answer(changes: Partial<PlayMoveResponse> = {}): PlayMoveResponse {
	return {
		result: "book",
		in_repertoire: true,
		counts_as_mistake: false,
		move: MOVES.e4,
		expected_moves: [],
		other_opening: null,
		mistake: null,
		engine: null,
		surprise: null,
		progress: playProgress(),
		...changes,
	};
}

const SURPRISE = { ply: 2, move: MOVES.e5, loss_cp: 60, opening: null };

const OTHER_OPENING: OpeningRef = {
	name: "Test Gambit",
	eco: "C20",
	course_id: "test-gambit",
	line_id: null,
	course_name: "Test Gambit for White",
	course_match: "opening",
};

const COURSE_HINT: PlayHint = {
	source: "course",
	in_repertoire: true,
	moves: [{ move: MOVES.e4, loss_cp: null, courses: [{ id: COURSE.id, name: COURSE.name }] }],
};
const ENGINE_HINT: PlayHint = {
	source: "engine",
	in_repertoire: true,
	moves: [
		{ move: MOVES.e4, loss_cp: 0, courses: [] },
		{ move: MOVES.Nf3, loss_cp: 20, courses: [] },
		{ move: MOVES.e5, loss_cp: 1, courses: [] },
	],
};

/** 1.e4 e5 2.Nf3 finishes the fixture line; 2.Qh5 is a mistake. */
const followLine =
	(quiz: PlayQuiz | null): ApiHandler =>
	(body) => {
		const { move } = body as PlayMoveRequest;
		if (move === "e2e4") {
			return answer();
		}
		if (move === "g1f3") {
			return answer({
				move: MOVES.Nf3,
				progress: playProgress({
					opponent_reply: null,
					finished: true,
					quiz,
					line: {
						course_id: COURSE.id,
						course_name: COURSE.name,
						line_id: LINE.id,
						line_name: LINE.name,
					},
				}),
			});
		}
		return answer({
			result: "engine_mistake",
			counts_as_mistake: true,
			move: MOVES.Qh5,
			expected_moves: [MOVES.Nf3],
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

function api(judge: ApiHandler, extra: Record<string, ApiHandler> = {}) {
	return mockApi({
		"GET /api/health": () => HEALTHY,
		"GET /api/settings": () => SETTINGS,
		"POST /api/analysis/evaluate": () => ({
			available: true,
			engine_name: "Stockfish 17.1",
			depth: 16,
			score_cp: 40,
			mate: null,
			best_move: null,
			outcome: null,
		}),
		"POST /api/progress/attempts": () => ({
			attempt: attemptOut({ mode: "play" }),
			progress: itemProgress(),
		}),
		"GET /api/openings/courses/italian-test/lines/giuoco-piano": () => LINE,
		"POST /api/openings/play/judge-move": judge,
		"POST /api/openings/play/grade": () => GRADE,
		...extra,
	});
}

async function start(side: "White" | "Black") {
	const user = userEvent.setup();
	renderRoute("/openings/play");
	await user.click(await screen.findByLabelText(side));
	await user.click(screen.getByRole("button", { name: "Start" }));
	return user;
}

async function typeMove(text: string) {
	const user = userEvent.setup();
	await screen.findByText("Your move.");
	const input = screen.getByLabelText("Type a move");
	await user.clear(input);
	await user.type(input, `${text}{Enter}`);
}

const findQuestions = () => screen.findByRole("heading", { name: "Evaluate the position" });

describe("RandomPlayPage", () => {
	it("plays a line without giving anything away, then grades the answers", async () => {
		const { calls } = api(followLine(QUIZ));
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Nf3");
		expect(await findQuestions()).toHaveFocus();

		// Neither the opening's name nor the evaluation is shown before the answers.
		expect(document.body).not.toHaveTextContent("Giuoco Piano");
		expect(document.body).not.toHaveTextContent("Italian");
		expect(screen.queryByRole("img", { name: /Engine evaluation/ })).not.toBeInTheDocument();
		expect(calls.some((call) => call.route === "POST /api/analysis/evaluate")).toBe(false);

		const check = screen.getByRole("button", { name: "Check my answers" });
		await user.click(screen.getByLabelText("About equal"));
		expect(check).toBeDisabled();
		await user.click(screen.getByLabelText("King safety"));
		await user.click(screen.getByLabelText("Develop quickly."));
		await user.click(check);

		expect(await screen.findByRole("heading", { name: "Giuoco Piano" })).toHaveFocus();
		const result = screen.getByRole("list", { name: "Result" });
		expect(result).toHaveTextContent("Memory0 mistakes");
		expect(result).toHaveTextContent("Understanding2 of 3 right");
		expect(result).not.toHaveTextContent("Surprise");
		expect(screen.getByText(/close to the limit/)).toBeInTheDocument();
		expect(screen.getByText("White has more pieces out.")).toBeInTheDocument();
		expect(await screen.findByText("White develops quickly.")).toBeInTheDocument();
		expect(screen.getByRole("img", { name: /Engine evaluation/ })).toBeInTheDocument();

		const sent = calls.find((call) => call.route === "POST /api/openings/play/grade")?.body;
		const first = calls.find((call) => call.route === "POST /api/openings/play/judge-move");
		expect(sent).toEqual({
			side: "white",
			seed: (first?.body as PlayMoveRequest).seed,
			moves: ["e2e4", "e7e5", "g1f3"],
			evaluation: "equal",
			factor: "king-safety",
			plan: 1,
		});
		const saved = calls.filter((call) => call.route === "POST /api/progress/attempts");
		expect(saved.map((call) => call.body)).toEqual([
			{
				item_type: "opening_line",
				item_id: "italian-test/giuoco-piano",
				mode: "play",
				mistakes: 0,
				hints_used: 0,
				failed: false,
			},
		]);
	});

	it("lets a wrong move be taken back and shows the right one only on request", async () => {
		const { calls } = api(followLine(null));
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Qh5");
		expect(await screen.findByRole("heading", { name: "Qh5 is a mistake" })).toBeVisible();
		const panel = screen.getByRole("region", { name: "Qh5 is a mistake" });
		expect(panel).not.toHaveTextContent("Nf3");
		await user.click(screen.getByRole("button", { name: "Show the move" }));
		expect(panel).toHaveTextContent("Your repertoire plays Nf3");
		await user.click(screen.getByRole("button", { name: /Take back/ }));

		await typeMove("Nf3");
		await findQuestions();
		// A line without written questions asks only for the evaluation.
		expect(screen.queryByText("What matters most here?")).not.toBeInTheDocument();
		const saved = calls.find((call) => call.route === "POST /api/progress/attempts");
		expect(saved?.body).toMatchObject({ mistakes: 1, failed: true });
	});

	it("reveals a surprise after the answer and does not save the game", async () => {
		let answers = 0;
		const { calls } = api(
			(body) => {
				const { move } = body as PlayMoveRequest;
				if (move === "e2e4") {
					return answer();
				}
				answers += 1;
				return answer({
					result: "good_reply",
					in_repertoire: false,
					move: MOVES.Nf3,
					surprise: SURPRISE,
					progress: playProgress({ opponent_reply: null, finished: true }),
				});
			},
			{
				"POST /api/openings/play/grade": () => ({
					evaluation: GRADE.evaluation,
					factor: null,
					plan: null,
				}),
			},
		);
		const user = await start("White");
		await typeMove("e4");
		await screen.findByText("Your move.");
		expect(screen.queryByText("Your opponent left the repertoire")).not.toBeInTheDocument();
		await typeMove("Nf3");
		expect(await screen.findByText("Your opponent left the repertoire")).toBeInTheDocument();
		expect(answers).toBe(1);

		await findQuestions();
		await user.click(screen.getByLabelText("I am slightly better"));
		await user.click(screen.getByRole("button", { name: "Check my answers" }));
		const result = await screen.findByRole("list", { name: "Result" });
		expect(within(result).getByText("Surprise")).toBeInTheDocument();
		expect(screen.getByText(/does not change your reviews/)).toBeInTheDocument();
		expect(calls.some((call) => call.route === "POST /api/progress/attempts")).toBe(false);
	});

	it("plays a rejected move anyway, shows what it costs and links the course", async () => {
		const mistake = followLine(null);
		const { calls } = api((body) => {
			const { keep, move } = body as PlayMoveRequest;
			const judged = mistake(body) as PlayMoveResponse;
			if (move !== "d1h5") {
				return judged;
			}
			return keep
				? {
						...judged,
						counts_as_mistake: false,
						other_opening: OTHER_OPENING,
						progress: playProgress({ opponent_reply: null, finished: true }),
					}
				: { ...judged, other_opening: OTHER_OPENING };
		});
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Qh5");
		await user.click(await screen.findByRole("button", { name: "Play it anyway" }));

		expect(
			await screen.findByRole("heading", { name: "Outside your repertoire" }),
		).toBeVisible();
		expect(screen.getByText(/0.6 pawns worse than the engine's best move/)).toBeVisible();
		const moves = screen.getByRole("list", { name: "Moves played" });
		expect(moves).toHaveTextContent("0.6 pawns worse than the best move");
		const link = screen.getByRole("link", { name: /Test Gambit for White/ });
		expect(link).toHaveAttribute("href", "/openings/test-gambit");
		expect(link).toHaveAttribute("target", "_blank");
		const judged = calls.filter((call) => call.route === "POST /api/openings/play/judge-move");
		expect(judged.map((call) => (call.body as PlayMoveRequest).keep)).toEqual([
			false,
			false,
			true,
		]);

		await findQuestions();
		await user.click(screen.getByLabelText("About equal"));
		await user.click(screen.getByRole("button", { name: "Check my answers" }));
		expect(await screen.findByRole("heading", { name: "Test Gambit" })).toHaveFocus();
		// The mistake was made in the repertoire and is counted once.
		const result = screen.getByRole("list", { name: "Result" });
		expect(result).toHaveTextContent("Memory1 mistake, left with Qh5");
		expect(result).toHaveTextContent("After leaving0 mistakes");
		expect(calls.some((call) => call.route === "POST /api/progress/attempts")).toBe(false);
	});

	it("gives course and engine hints in two steps and counts them", async () => {
		const { calls } = api(followLine(null), {
			"POST /api/openings/play/hint": (body) =>
				(body as { source: string }).source === "course" ? COURSE_HINT : ENGINE_HINT,
		});
		const user = await start("White");
		await user.click(await screen.findByRole("button", { name: "Course hint" }));
		expect(await screen.findByText("Your courses move the marked piece.")).toBeVisible();
		expect(screen.queryByRole("list", { name: "Course moves" })).not.toBeInTheDocument();
		await user.click(screen.getByRole("button", { name: "Show the move" }));
		const courseMoves = screen.getByRole("list", { name: "Course moves" });
		expect(courseMoves).toHaveTextContent("e4");
		expect(within(courseMoves).getByRole("link", { name: /^Italian Game/ })).toHaveAttribute(
			"href",
			`/openings/${COURSE.id}`,
		);

		await user.click(screen.getByRole("button", { name: "Engine hint" }));
		await user.click(await screen.findByRole("button", { name: "Show the moves" }));
		expect(screen.getByRole("list", { name: "Engine moves" })).toHaveTextContent(
			/0.2 pawns behind the best.*about as good as the best/,
		);

		await typeMove("e4");
		await typeMove("Nf3");
		await findQuestions();
		const saved = calls.find((call) => call.route === "POST /api/progress/attempts");
		expect(saved?.body).toMatchObject({ mistakes: 0, hints_used: 2, failed: true });
	});

	it("says when a hint has nothing to offer or cannot be loaded", async () => {
		api(followLine(null), {
			"POST /api/openings/play/hint": (body) =>
				(body as { source: string }).source === "course"
					? { source: "course", in_repertoire: false, moves: [] }
					: { status: 500, body: { error: { code: "internal_error", message: "" } } },
		});
		const user = await start("White");
		await user.click(await screen.findByRole("button", { name: "Course hint" }));
		expect(await screen.findByText(/do not reach this position/)).toBeVisible();
		await user.click(screen.getByRole("button", { name: "Engine hint" }));
		expect(await screen.findByText(/hint could not be loaded/)).toBeVisible();
	});

	it("starts another random opening at any step", async () => {
		const { calls } = api(followLine(null));
		const user = await start("White");
		const newOpening = () => screen.getByRole("button", { name: /New random opening/ });
		await typeMove("e4");
		await typeMove("Qh5");
		await screen.findByRole("heading", { name: "Qh5 is a mistake" });
		await user.click(newOpening());
		expect(await screen.findByText("Your move.")).toBeVisible();
		expect(screen.queryByText("e5")).not.toBeInTheDocument();
		expect(screen.getByRole("heading", { name: "Random opening" })).toHaveFocus();

		await typeMove("e4");
		await typeMove("Nf3");
		await findQuestions();
		await user.click(newOpening());
		expect(await screen.findByText("Your move.")).toBeVisible();
		const seeds = calls
			.filter((call) => call.route === "POST /api/openings/play/judge-move")
			.map((call) => (call.body as PlayMoveRequest).seed);
		expect(new Set(seeds).size).toBe(2);
	});

	it("lets the opponent start when the user plays Black", async () => {
		const { calls } = api(() => answer(), {
			"POST /api/openings/play/opponent-move": () =>
				playProgress({ opponent_reply: MOVES.e4 }),
		});
		await start("Black");
		await screen.findByText("Your move.");
		const moves = screen.getByRole("list", { name: "Moves played" });
		expect(within(moves).getByText("e4")).toBeInTheDocument();
		const opening = calls.find(
			(call) => call.route === "POST /api/openings/play/opponent-move",
		);
		expect(opening?.body).toMatchObject({ side: "black", moves: [] });
	});

	it("says when the answers cannot be checked and lets the user try again", async () => {
		api(followLine(null), {
			"POST /api/openings/play/grade": () => ({
				status: 500,
				body: { error: { code: "internal_error", message: "Broken", details: null } },
			}),
		});
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Nf3");
		await findQuestions();
		await user.click(screen.getByLabelText("About equal"));
		await user.click(screen.getByRole("button", { name: "Check my answers" }));
		expect(await screen.findByRole("alert")).toHaveTextContent("could not be checked");
		expect(screen.getByRole("button", { name: "Check my answers" })).toBeEnabled();
	});
});
