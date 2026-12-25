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
	BlockOut,
	PlayGradeResponse,
	PlayHint,
	PlayMoveRequest,
	PlayMoveResponse,
	PlayProgress,
	PlayQuiz,
	PlayReview,
	RatedGameResult,
	ReviewedMove,
} from "./api";

const QUIZ: PlayQuiz = {
	advantages: ["king-safety", "development", "space"],
	plans: ["Trade queens.", "Develop quickly."],
};

const GRADE: PlayGradeResponse = {
	evaluation: { correct: true, band: "slightly_better", score_cp: 40, mate: null },
	advantages: {
		correct: false,
		found: ["development"],
		missed: ["space"],
		arguable: [],
		wrong: ["king-safety"],
		why: { text: "White has more pieces out.", provenance: SOURCED },
	},
	plan: {
		correct: true,
		answer: 1,
		why: { text: "Open lines help the better developed side.", provenance: AI },
	},
};

function playProgress(changes: Partial<PlayProgress> = {}): PlayProgress {
	return {
		opponent_reply: MOVES.e5,
		finished: false,
		opening: null,
		line: null,
		quiz: null,
		...changes,
	};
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
		progress: playProgress(),
		...changes,
	};
}

function reviewed(ply: number, changes: Partial<ReviewedMove>): ReviewedMove {
	return {
		ply,
		move: MOVES.e4,
		by_user: ply % 2 === 1,
		verdict: ply % 2 === 1 ? "theory" : null,
		theory: { move: changes.move ?? MOVES.e4, courses: [], opening: "Open Game" },
		theory_moves: [],
		mistake: null,
		engine: null,
		...changes,
	};
}

const REVIEW: PlayReview = {
	moves: [
		reviewed(1, {}),
		reviewed(2, { move: MOVES.e5 }),
		reviewed(3, {
			move: MOVES.Nf3,
			theory: {
				move: MOVES.Nf3,
				courses: [{ id: COURSE.id, name: COURSE.name }],
				opening: null,
			},
		}),
	],
	surprise: null,
	mistakes: 0,
	score: 1,
};

/** 2.Qh5 instead: a mistake, after a trap set with 1...e5. */
const WEAK_REVIEW: PlayReview = {
	moves: [
		reviewed(1, {}),
		reviewed(2, { move: MOVES.e5, theory: null }),
		reviewed(3, {
			move: MOVES.Qh5,
			verdict: "mistake",
			theory: null,
			theory_moves: [
				{
					move: MOVES.Nf3,
					courses: [{ id: COURSE.id, name: COURSE.name }],
					opening: null,
				},
			],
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
		}),
	],
	surprise: {
		kind: "trap",
		ply: 2,
		move: MOVES.e5,
		loss_cp: 20,
		trap: {
			name: "Test Trap",
			idea: { text: "It invites the queen.", provenance: AI },
			answer_move: MOVES.Nf3,
			answer: { text: "It develops.", provenance: AI },
			fell_for_it: true,
			fall_share: 0.413,
			players: "rated below 1200 on Lichess",
			games: 12345,
			source_url: "https://lichess.org/analysis",
			retrieved_at: "2026-12-25",
		},
	},
	mistakes: 1,
	score: 0.4,
};

const RATED: RatedGameResult = {
	rated: true,
	score: 0.4,
	rating_before: 1200,
	rating_after: 1177,
	games: 1,
};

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

/** What the free analysis asks for. */
const ANALYSIS: Record<string, ApiHandler> = {
	"POST /api/openings/analysis/theory": () => ({
		opening: null,
		moves: [],
		notes: [],
		trap: null,
	}),
	"POST /api/openings/analysis/move": () => REVIEW.moves[0],
};

function api(judge: ApiHandler, extra: Record<string, ApiHandler> = {}) {
	return mockApi({
		"GET /api/health": () => HEALTHY,
		"GET /api/settings": () => SETTINGS,
		"GET /api/openings/courses": () => [],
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
		"POST /api/openings/play/review": () => REVIEW,
		"GET /api/openings/play/blocks": () => [],
		"GET /api/progress/ratings": () => [],
		...extra,
	});
}

async function start(side: "White" | "Black", mode: "Training" | "Rated" = "Training") {
	const user = userEvent.setup();
	renderRoute("/openings");
	const box = await screen.findByRole("region", { name: "Random opening" });
	await user.click(within(box).getByLabelText(mode));
	await user.click(within(box).getByLabelText(side));
	await user.click(within(box).getByRole("link", { name: "Start" }));
	return user;
}

async function typeMove(text: string) {
	const user = userEvent.setup();
	await screen.findByText("Your move.");
	const input = screen.getByLabelText("Type a move");
	await user.clear(input);
	await user.type(input, `${text}{Enter}`);
}

/** The button beside the last move; the folded list of blocked replies has another one. */
const blockE5 = async () => {
	const [button] = await screen.findAllByRole("button", { name: "Don't play e5 again" });
	if (!button) {
		throw new Error("There is no button to block e5.");
	}
	return button;
};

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
		const advantages = screen.getByRole("group", { name: /What are your advantages/ });
		await user.click(within(advantages).getByLabelText("My king is safer"));
		await user.click(within(advantages).getByLabelText("More space"));
		await user.click(within(advantages).getByLabelText("Better development"));
		// A second click takes an answer back.
		await user.click(within(advantages).getByLabelText("More space"));
		await user.click(screen.getByLabelText("Develop quickly."));
		await user.click(check);

		expect(await screen.findByRole("heading", { name: "Giuoco Piano" })).toHaveFocus();
		const result = screen.getByRole("list", { name: "Result" });
		expect(result).toHaveTextContent("In your courses0 mistakes");
		expect(result).toHaveTextContent("Understanding2 of 3 right");
		expect(result).not.toHaveTextContent("Outside them");
		expect(screen.getByText(/close to the limit/)).toBeInTheDocument();
		expect(screen.getByText("White has more pieces out.")).toBeInTheDocument();
		expect(screen.getByText("Partly right")).toBeVisible();
		expect(screen.getByRole("list", { name: "Your advantages" })).toHaveTextContent(
			/Better development right.*More space you missed this.*My king is safer not an advantage here/,
		);
		expect(await screen.findByText("White develops quickly.")).toBeInTheDocument();
		expect(screen.getByRole("img", { name: /Engine evaluation/ })).toBeInTheDocument();

		const sent = calls.find((call) => call.route === "POST /api/openings/play/grade")?.body;
		const first = calls.find((call) => call.route === "POST /api/openings/play/judge-move");
		expect(sent).toEqual({
			side: "white",
			seed: (first?.body as PlayMoveRequest).seed,
			mode: "training",
			surprise: "sometimes",
			blocked: { moves: [], openings: [] },
			moves: ["e2e4", "e7e5", "g1f3"],
			evaluation: "equal",
			advantages: ["king-safety", "development"],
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

	it('does not combine "No clear advantage" with an advantage', async () => {
		api(followLine({ ...QUIZ, advantages: ["space", "development", "none"] }));
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Nf3");
		await findQuestions();
		const space = screen.getByLabelText("More space");
		const none = screen.getByLabelText("No clear advantage");
		await user.click(space);
		await user.click(none);
		expect(none).toBeChecked();
		expect(space).not.toBeChecked();
		await user.click(space);
		expect(none).not.toBeChecked();
		expect(space).toBeChecked();
	});

	it("lets a wrong move be taken back and shows the right one only on request", async () => {
		const { calls } = api(followLine(null));
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Qh5");
		expect(await screen.findByRole("heading", { name: "Qh5 is a mistake" })).toBeVisible();
		const panel = screen.getByRole("region", { name: "Qh5 is a mistake" });
		expect(panel).not.toHaveTextContent("Nf3");
		expect(panel).toHaveTextContent("Reply: Nc6");
		await user.click(screen.getByRole("button", { name: "Show the move" }));
		expect(panel).toHaveTextContent("Your courses play Nf3");
		await user.click(screen.getByRole("button", { name: /Take back/ }));

		await typeMove("Nf3");
		await findQuestions();
		// A line without written questions asks only for the evaluation.
		expect(screen.queryByText(/What are your advantages/)).not.toBeInTheDocument();
		const saved = calls.find((call) => call.route === "POST /api/progress/attempts");
		expect(saved?.body).toMatchObject({ mistakes: 1, failed: true });
	});

	it("tells the trap only at the end and does not save a game outside the courses", async () => {
		const { calls } = api(
			(body) =>
				(body as PlayMoveRequest).move === "e2e4"
					? answer()
					: answer({
							result: "playable",
							in_repertoire: false,
							move: MOVES.Qh5,
							progress: playProgress({ opponent_reply: null, finished: true }),
						}),
			{
				"POST /api/openings/play/grade": () => ({
					evaluation: GRADE.evaluation,
					advantages: null,
					plan: null,
				}),
				"POST /api/openings/play/review": () => WEAK_REVIEW,
			},
		);
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Qh5");
		await findQuestions();
		expect(document.body).not.toHaveTextContent("Test Trap");
		await user.click(screen.getByLabelText("I am slightly better"));
		await user.click(screen.getByRole("button", { name: "Check my answers" }));

		expect(await screen.findByText("A trap: Test Trap")).toBeInTheDocument();
		expect(screen.getByText("You fell for it.")).toBeInTheDocument();
		expect(screen.getByText(/41% of players rated below 1200 on Lichess/)).toHaveTextContent(
			"12,345 games",
		);
		expect(screen.getByText(/does not change your reviews/)).toBeInTheDocument();
		expect(calls.some((call) => call.route === "POST /api/progress/attempts")).toBe(false);
	});

	it("reviews every move and shows its position on the board", async () => {
		api(followLine(null), { "POST /api/openings/play/review": () => WEAK_REVIEW });
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Nf3");
		await findQuestions();
		await user.click(screen.getByLabelText("About equal"));
		await user.click(screen.getByRole("button", { name: "Check my answers" }));

		const review = await screen.findByRole("region", { name: "Your moves" });
		expect(review).toHaveTextContent("Theory 1");
		expect(review).toHaveTextContent("Mistake 1");
		// The last move is explained first: theory's move and the engine's.
		const detail = within(review).getByText(/2\. Qh5/, { selector: "h4" }).parentElement;
		expect(detail).toHaveTextContent("Mistake");
		expect(detail).toHaveTextContent("It is not in your courses or the opening table.");
		expect(detail).toHaveTextContent("0.6 pawns worse");
		expect(detail).toHaveTextContent("Theory plays:Nf3 Italian Game (test)");

		await user.click(within(review).getByRole("button", { name: "e4" }));
		expect(screen.getByLabelText(/^Chess board\./)).toHaveAccessibleName(/Last move: e4\./);
		expect(review).toHaveTextContent("Known opening: Open Game.");
		await user.keyboard("{ArrowRight}");
		expect(screen.getByLabelText(/^Chess board\./)).toHaveAccessibleName(/Last move: e5\./);
		await user.click(within(review).getByRole("button", { name: "Qh5" }));
		expect(within(review).getByText(/2\. Qh5/, { selector: "h4" })).toBeVisible();
	});

	it("plays a mistake anyway, shows what it costs and links the course", async () => {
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
						progress: playProgress({
							opponent_reply: null,
							finished: true,
							opening: OTHER_OPENING,
						}),
					}
				: { ...judged, other_opening: OTHER_OPENING };
		});
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Qh5");
		const card = await screen.findByRole("region", { name: "Qh5 is a mistake" });
		expect(card).toHaveTextContent("It costs about 0.6 pawns. It leads to the Test Gambit.");
		await user.click(screen.getByRole("button", { name: "Play it anyway" }));

		await findQuestions();
		// What the opening is called so far is always at the top of the panel.
		expect(screen.getByText("Test Gambit")).toBeVisible();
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

		await user.click(screen.getByLabelText("About equal"));
		await user.click(screen.getByRole("button", { name: "Check my answers" }));
		expect(await screen.findByRole("heading", { name: "Test Gambit" })).toHaveFocus();
		// The mistake was made in the courses and is counted once.
		const result = screen.getByRole("list", { name: "Result" });
		expect(result).toHaveTextContent("In your courses1 mistake");
		expect(result).toHaveTextContent("Outside them0 mistakes");
		expect(calls.some((call) => call.route === "POST /api/progress/attempts")).toBe(false);
	});

	it("plays theory outside the courses on without a word", async () => {
		api((body) =>
			(body as PlayMoveRequest).move === "e2e4"
				? answer()
				: answer({
						result: "theory",
						move: MOVES.Qh5,
						other_opening: OTHER_OPENING,
						expected_moves: [MOVES.Nf3],
						progress: playProgress({
							opponent_reply: null,
							finished: true,
							opening: OTHER_OPENING,
						}),
					}),
		);
		await start("White");
		await typeMove("e4");
		await typeMove("Qh5");
		await findQuestions();
		expect(screen.queryByRole("button", { name: "Take back" })).not.toBeInTheDocument();
		expect(screen.getByRole("list", { name: "Moves played" })).not.toHaveTextContent("worse");
	});

	it("plays a rated game to the end without a hint of a mistake, then changes the rating", async () => {
		const { calls } = api(
			(body) =>
				answer({
					result: "accepted",
					move: (body as PlayMoveRequest).move === "e2e4" ? MOVES.e4 : MOVES.Qh5,
					progress:
						(body as PlayMoveRequest).move === "e2e4"
							? playProgress()
							: playProgress({
									opponent_reply: null,
									finished: true,
									line: {
										course_id: COURSE.id,
										course_name: COURSE.name,
										line_id: LINE.id,
										line_name: LINE.name,
									},
								}),
				}),
			{
				"POST /api/openings/play/review": () => WEAK_REVIEW,
				"POST /api/openings/play/rated-games": () => RATED,
			},
		);
		const user = await start("White", "Rated");
		await typeMove("e4");
		expect(screen.queryByRole("button", { name: /hint/ })).not.toBeInTheDocument();
		await typeMove("Qh5");
		await findQuestions();
		expect(screen.queryByText(/mistake/i)).not.toBeInTheDocument();
		expect(screen.queryByText("1177")).not.toBeInTheDocument();
		await user.click(screen.getByLabelText("About equal"));
		await user.click(screen.getByRole("button", { name: "Check my answers" }));

		expect(await screen.findByText("1177")).toBeVisible();
		expect(screen.getByText("−23")).toBeVisible();
		expect(screen.getByText(/This game scored 40 of 100/)).toBeVisible();
		const rated = calls.filter((call) => call.route === "POST /api/openings/play/rated-games");
		expect(rated).toHaveLength(1);
		expect(rated[0]?.body).toMatchObject({
			mode: "rated",
			start_rating: 1200,
			moves: ["e2e4", "e7e5", "d1h5"],
		});
		// The review counts the mistakes that nobody pointed out during the game.
		const saved = calls.find((call) => call.route === "POST /api/progress/attempts");
		expect(saved?.body).toMatchObject({ mistakes: 1, hints_used: 0, failed: false });
	});

	it("says when a game could not be rated", async () => {
		api(followLine(null), {
			"POST /api/openings/play/rated-games": () => ({
				rated: false,
				score: null,
				rating_before: null,
				rating_after: null,
				games: null,
			}),
		});
		const user = await start("White", "Rated");
		await typeMove("e4");
		await typeMove("Nf3");
		await findQuestions();
		await user.click(screen.getByLabelText("About equal"));
		await user.click(screen.getByRole("button", { name: "Check my answers" }));
		expect(await screen.findByText(/This game was not rated/)).toBeVisible();
	});

	it("asks for a start rating only until the side has a rating", async () => {
		api(followLine(null), {
			"GET /api/progress/ratings": () => [
				{
					item_type: "random_opening",
					item_id: "white",
					rating: 1234,
					start_rating: 1200,
					games: 3,
					history: [],
				},
			],
		});
		const user = userEvent.setup();
		const { router } = renderRoute("/openings");
		const box = await screen.findByRole("region", { name: "Random opening" });
		await user.click(within(box).getByLabelText("Rated"));
		expect(await within(box).findByText("1234")).toBeVisible();
		expect(within(box).queryByText("Start rating")).not.toBeInTheDocument();
		await user.click(within(box).getByLabelText("Black"));
		await user.click(within(box).getByLabelText("1600"));
		await user.click(within(box).getByRole("link", { name: "Start" }));
		expect(router.state.location.search).toBe(
			"?mode=rated&side=black&surprise=sometimes&start=1600",
		);
	});

	it("blocks a reply during the game, with effect from the next move on", async () => {
		let blocks: BlockOut[] = [];
		const { calls } = api(followLine(null), {
			"GET /api/openings/play/blocks": () => blocks,
			"POST /api/openings/play/blocks": () => {
				blocks = [
					{
						id: 5,
						side: "white",
						moves: [MOVES.e4],
						move: MOVES.e5,
						position_key: "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq -",
						opening: null,
					},
				];
				return blocks[0];
			},
		});
		const user = await start("White");
		await typeMove("e4");
		await user.click(await blockE5());
		expect((await screen.findAllByText(/will not play/))[0]).toBeVisible();
		const added = calls.find((call) => call.route === "POST /api/openings/play/blocks");
		expect(added?.body).toEqual({ side: "white", moves: ["e2e4"], move: "e7e5" });

		await typeMove("Qh5");
		await screen.findByRole("heading", { name: "Qh5 is a mistake" });
		await user.click(screen.getByRole("button", { name: /New game/ }));
		await typeMove("e4");
		const sent = calls
			.filter((call) => call.route === "POST /api/openings/play/judge-move")
			.map((call) => (call.body as PlayMoveRequest).blocked.moves.length);
		expect(sent).toEqual([0, 1, 1]);
	});

	it("allows blocking in a rated game and in the questions, and grades with the old list", async () => {
		const blocks: BlockOut[] = [];
		const { calls } = api(followLine(null), {
			"GET /api/openings/play/blocks": () => [...blocks],
			"POST /api/openings/play/blocks": () => {
				blocks.push({
					id: 5,
					side: "white",
					moves: [MOVES.e4],
					move: MOVES.e5,
					position_key: "rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq -",
					opening: null,
				});
				return blocks[0];
			},
			"DELETE /api/openings/play/blocks/5": () => {
				blocks.pop();
				return null;
			},
			"POST /api/openings/play/rated-games": () => RATED,
		});
		const user = await start("White", "Rated");
		await typeMove("e4");
		expect(await blockE5()).toBeVisible();
		await typeMove("Nf3");
		await findQuestions();
		await user.click(screen.getByText("Blocked replies"));
		const inGame = screen.getByRole("region", { name: "In this game" });
		await user.click(within(inGame).getByRole("button", { name: "Don't play e5 again" }));
		expect(await screen.findByText("Blocked replies (1)")).toBeVisible();

		await user.click(screen.getByLabelText("About equal"));
		await user.click(screen.getByRole("button", { name: "Check my answers" }));
		await screen.findByText("1177");
		// The block came after the bot's last decision, so it must not change how the game ended.
		for (const route of ["grade", "review", "rated-games"]) {
			const sent = calls.find((call) => call.route === `POST /api/openings/play/${route}`);
			expect(sent?.body).toMatchObject({ blocked: { moves: [], openings: [] } });
		}
		await user.click(screen.getByRole("button", { name: "Allow e5 again" }));
		expect(await screen.findByText("Blocked replies")).toBeVisible();
	});

	it("analyses a mistake during the game and goes back to it", async () => {
		const { calls } = api(followLine(null), ANALYSIS);
		const user = await start("White");
		await typeMove("e4");
		await typeMove("Qh5");
		await screen.findByRole("heading", { name: "Qh5 is a mistake" });
		await user.click(screen.getByRole("button", { name: "Analyse" }));
		expect(screen.getByText(/counts as not yet learned/)).toBeVisible();
		await user.click(screen.getByRole("button", { name: "Analyse anyway" }));

		expect(screen.getByRole("heading", { name: "Analysis" })).toHaveFocus();
		expect(screen.getByText("After White's move 2: Qh5.")).toBeVisible();
		await user.click(screen.getByRole("button", { name: /Back to the game/ }));
		await user.click(await screen.findByRole("button", { name: "Take back" }));
		// The price is paid, so it is not asked for again.
		await user.click(screen.getByRole("button", { name: "Analyse" }));
		await user.click(screen.getByRole("button", { name: /Back to the game/ }));
		await typeMove("Nf3");
		await findQuestions();
		const saved = calls.find((call) => call.route === "POST /api/progress/attempts");
		expect(saved?.body).toMatchObject({ failed: true });
	});

	it("does not rate a game that was analysed before its end", async () => {
		const { calls } = api(followLine(null), ANALYSIS);
		const user = await start("White", "Rated");
		await typeMove("e4");
		await screen.findByText("Your move.");
		await user.click(screen.getByRole("button", { name: "Analyse" }));
		expect(screen.getByText(/will not be rated/)).toBeVisible();
		await user.click(screen.getByRole("button", { name: "Keep playing" }));
		expect(screen.getByText("Rated")).toBeVisible();
		await user.click(screen.getByRole("button", { name: "Analyse" }));
		await user.click(screen.getByRole("button", { name: "Analyse anyway" }));
		await user.click(screen.getByRole("button", { name: /Back to the game/ }));
		expect(screen.getByText("Training")).toBeVisible();
		await typeMove("Nf3");
		await findQuestions();

		// After the end the analysis is free, and the chosen answers are still there.
		await user.click(screen.getByLabelText("About equal"));
		await user.click(screen.getByRole("button", { name: "Analyse" }));
		await user.click(screen.getByRole("button", { name: /Back to the game/ }));
		expect(screen.getByLabelText("About equal")).toBeChecked();
		await user.click(screen.getByRole("button", { name: "Check my answers" }));
		const result = await screen.findByRole("list", { name: "Result" });
		expect(result).toHaveTextContent("Analysisused, so not rated");
		expect(calls.some((call) => call.route.endsWith("/rated-games"))).toBe(false);
		const judged = calls.filter((call) => call.route.endsWith("/play/judge-move"));
		expect(judged.map((call) => (call.body as PlayMoveRequest).mode)).toEqual([
			"rated",
			"training",
		]);
	});

	it("allows a blocked reply again and blocks an opening by name", async () => {
		const { calls } = api(followLine(null), {
			"GET /api/openings/play/blocks": () => [
				{
					id: 7,
					side: "white",
					moves: [MOVES.e4],
					move: MOVES.e5,
					position_key: "x",
					opening: null,
				},
			],
			"DELETE /api/openings/play/blocks/7": () => null,
			"GET /api/openings/play/opening-names": () => ["Sicilian Defense"],
			"POST /api/openings/play/blocks": () => ({ id: 8 }),
		});
		const user = userEvent.setup();
		renderRoute("/openings");
		await user.click(await screen.findByText("Blocked replies (1)"));
		expect(screen.getByText(/after 1\.e4/)).toBeVisible();
		await user.click(screen.getByRole("button", { name: "Allow e5 again" }));
		await user.type(screen.getByLabelText(/Block an opening/), "sicil");
		await user.click(await screen.findByRole("button", { name: "Block Sicilian Defense" }));
		const routes = calls.map((call) => call.route);
		expect(routes).toContain("DELETE /api/openings/play/blocks/7");
		const added = calls.find((call) => call.route === "POST /api/openings/play/blocks");
		expect(added?.body).toEqual({ side: "white", moves: [], opening: "Sicilian Defense" });
	});

	it("sends the chosen side and surprise frequency", async () => {
		const user = userEvent.setup();
		const { calls } = api(followLine(null));
		renderRoute("/openings");
		const box = await screen.findByRole("region", { name: "Random opening" });
		await user.click(within(box).getByLabelText("Always"));
		expect(within(box).getByText(/in every game/)).toBeVisible();
		await user.click(within(box).getByRole("link", { name: "Start" }));
		await typeMove("e4");
		await screen.findByText("Your move.");
		const judged = calls.find((call) => call.route === "POST /api/openings/play/judge-move");
		expect(judged?.body).toMatchObject({ side: "white", surprise: "always" });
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
		const newOpening = () => screen.getByRole("button", { name: /New game/ });
		await typeMove("e4");
		await typeMove("Qh5");
		await screen.findByRole("heading", { name: "Qh5 is a mistake" });
		await user.click(newOpening());
		expect(await screen.findByText("Your move.")).toBeVisible();
		expect(screen.queryByText("e5")).not.toBeInTheDocument();
		expect(screen.getByRole("heading", { level: 1, name: "Random opening" })).toHaveFocus();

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
