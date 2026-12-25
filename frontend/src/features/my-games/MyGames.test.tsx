import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { HEALTHY, NOW_ISO, SETTINGS } from "../../test/fixtures";
import { type ApiHandler, mockApi } from "../../test/mockApi";
import { renderRoute } from "../../test/renderRoute";
import type {
	Estimate,
	JobOut,
	OpeningDetail,
	OpeningRow,
	PlayerOut,
	ReportOut,
	ResultStats,
} from "./api";
import { describeLabel, formatPawns, formatRatingDifference, formatScore } from "./format";
import { pageOf } from "./paging";
import { nextSort, sortRows } from "./sortOpenings";

const PLAYER = "test_player";
const ITALIAN_COURSE = { course_id: "italian-test", course_name: "Italian Game (test)" };
const ITALIAN_FEN = "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3";
const INTERVAL_ESTIMATE: Estimate = { n: 12, mean: 0.06, interval: { low: -0.03, high: 0.15 } };
const RATING_ESTIMATE: Estimate = { n: 12, mean: 42.4, interval: { low: -20.6, high: 105 } };

function stats(overrides: Partial<ResultStats> = {}): ResultStats {
	return {
		games: 12,
		wins: 6,
		draws: 2,
		losses: 4,
		win_rate: 0.5,
		score: { n: 12, mean: 0.5833, interval: { low: 0.31, high: 0.86 } },
		performance: INTERVAL_ESTIMATE,
		rating_difference: RATING_ESTIMATE,
		label: "no_clear_difference",
		...overrides,
	};
}

function row(overrides: Partial<OpeningRow> = {}): OpeningRow {
	return {
		color: "white",
		family: "Italian Game",
		variation: null,
		eco_codes: ["C50"],
		stats: stats(),
		evaluation: {
			checked: 0,
			average_cp: null,
			averaged_games: 0,
			mates_for_me: 0,
			mates_against_me: 0,
		},
		variations: [],
		...overrides,
	};
}

const PLAYER_OUT: PlayerOut = {
	username: PLAYER,
	source: "Chess.com",
	last_import_at: NOW_ISO,
	data_updated_at: NOW_ISO,
	requested_count: 100,
	time_class: "all",
	rated_only: true,
	found: 14,
	skipped: [],
	rated_unknown: 0,
	stored_games: 14,
};

function report(overrides: Partial<ReportOut> = {}): ReportOut {
	return {
		player: PLAYER_OUT,
		time_class: null,
		time_classes: [
			{ time_class: "blitz", games: 12 },
			{ time_class: "rapid", games: 2 },
		],
		games: 14,
		sides: [
			{ color: "white", stats: stats() },
			{ color: "black", stats: stats({ games: 2, wins: 1, draws: 0, losses: 1 }) },
		],
		strongest: [],
		weakest: [
			{ color: "black", family: "Sicilian Defense", stats: stats({ label: "needs_work" }) },
		],
		openings: [
			row({
				course: ITALIAN_COURSE,
				preview_fen: ITALIAN_FEN,
				variations: [
					row({
						variation: "Giuoco Piano",
						stats: stats({ games: 9 }),
						course: ITALIAN_COURSE,
					}),
					row({ variation: null, stats: stats({ games: 3 }), course: ITALIAN_COURSE }),
				],
			}),
			row({ color: "black", family: "Sicilian Defense", stats: stats({ games: 2 }) }),
		],
		analysis: {
			checked: 0,
			total: 14,
			engine_available: true,
			nodes: 150000,
			eval_ply: 20,
			mistake_loss_cp: 100,
		},
		train_next: [
			{
				kind: "deviation",
				title: "Practise Italian Game (test)",
				reason: "In 3 games you played d3 (White's move 4) where the course plays c3.",
				color: "white",
				family: null,
				course_id: "italian-test",
				line_id: "giuoco-piano",
				fen: null,
			},
		],
		min_games_for_label: 10,
		...overrides,
	};
}

const DETAIL: OpeningDetail = {
	row: row({ stats: stats({ games: 12 }), preview_fen: ITALIAN_FEN }),
	mistakes: [
		{
			fen: "r1bqk1nr/pppp1ppp/2n5/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
			ply: 7,
			played: { uci: "d2d3", san: "d3" },
			best: { uci: "c2c3", san: "c3" },
			count: 3,
			average_loss_cp: 200,
		},
	],
	courses: [
		{
			course_id: "italian-test",
			course_name: "Italian Game (test)",
			entered: 6,
			left_by_me: 3,
			left_by_opponent: 1,
			reached_line_end: 2,
			ended_in_course: 0,
		},
	],
	deviations: [
		{
			course_id: "italian-test",
			course_name: "Italian Game (test)",
			line_id: "giuoco-piano",
			fen: "r1bqk1nr/pppp1ppp/2n5/2b1p3/2B1P3/5N2/PPPP1PPP/RNBQK2R w KQkq - 4 4",
			ply: 7,
			played: { uci: "d2d3", san: "d3" },
			course_moves: [{ uci: "c2c3", san: "c3" }],
			count: 3,
		},
	],
	uncovered: [
		{
			course_id: "italian-test",
			course_name: "Italian Game (test)",
			line_id: "giuoco-piano",
			fen: "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
			ply: 6,
			played: { uci: "f8e7", san: "Be7" },
			course_moves: [
				{ uci: "f8c5", san: "Bc5" },
				{ uci: "g8f6", san: "Nf6" },
			],
			count: 1,
		},
	],
	games: [
		{
			url: "https://www.chess.com/game/live/11",
			end_time: NOW_ISO,
			opponent: "opponent_11",
			opponent_rating: 1490,
			my_rating: 1500,
			result: "loss",
			termination: "resigned",
			time_class: "blitz",
			opening: "Italian Game: Giuoco Piano",
			checked: true,
			eval_cp: -200,
			eval_mate: null,
		},
	],
};

function job(overrides: Partial<JobOut> = {}): JobOut {
	return {
		id: 1,
		kind: "import",
		username: PLAYER,
		status: "running",
		done: 1,
		total: 3,
		message: "Reading 2026/11 (40 games)",
		started_at: NOW_ISO,
		finished_at: null,
		import_result: null,
		analysis_result: null,
		error: null,
		...overrides,
	};
}

function api(routes: Record<string, ApiHandler>) {
	return mockApi({
		"GET /api/health": () => HEALTHY,
		"GET /api/settings": () => SETTINGS,
		"GET /api/my-games/jobs/current": () => ({ job: null }),
		...routes,
	});
}

describe("MyGamesPage", () => {
	it("says it is not affiliated and invites an import when nothing is imported", async () => {
		api({ "GET /api/my-games/players": () => [] });
		renderRoute("/my-games");
		expect(await screen.findByText("No games imported yet.")).toBeInTheDocument();
		expect(screen.getByText(/not affiliated with Chess.com/)).toBeInTheDocument();
		expect(screen.getByRole("button", { name: "Import" })).toBeEnabled();
	});

	it("starts an import, shows progress, then the result", async () => {
		let polls = 0;
		const { calls } = api({
			"GET /api/my-games/players": () => [],
			"POST /api/my-games/imports": () => ({ status: 202, body: job() }),
			"GET /api/my-games/jobs/current": () => {
				polls += 1;
				return {
					job:
						polls < 2
							? null
							: job({
									status: "done",
									message: "Finished",
									import_result: {
										requested: 100,
										found: 14,
										new: 14,
										skipped: [{ reason: "variant", count: 2 }],
										filtered_out: 1,
										rated_unknown: 0,
										archives_read: 2,
									},
								}),
				};
			},
		});
		const user = userEvent.setup();
		renderRoute("/my-games");
		await user.type(await screen.findByLabelText("Chess.com username"), "Test_Player");
		await user.selectOptions(screen.getByLabelText("Games"), "200");
		await user.selectOptions(screen.getByLabelText("Time class"), "blitz");
		await user.click(screen.getByRole("button", { name: "Import" }));
		expect(
			await screen.findByRole("progressbar", { name: "Import progress" }),
		).toBeInTheDocument();
		expect(calls.find((call) => call.route === "POST /api/my-games/imports")?.body).toEqual({
			username: "Test_Player",
			count: 200,
			time_class: "blitz",
			rated_only: true,
		});
		expect(screen.getByRole("button", { name: "Import" })).toBeDisabled();
		expect(await screen.findByText(/Found/, {}, { timeout: 3000 })).toHaveTextContent(
			"Found 14 of 100 requested games for test_player (14 new).",
		);
		expect(screen.getByText("Left out: 2 chess variants.")).toBeInTheDocument();
	});

	it("shows the report: summary, suggestions, engine check and openings", async () => {
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () => report(),
		});
		renderRoute("/my-games");
		expect(await screen.findByRole("heading", { name: PLAYER })).toBeInTheDocument();
		expect(
			await screen.findByText(/These results mix time classes \(Blitz 12, Rapid 2\)/),
		).toBeInTheDocument();
		expect(screen.getByText(/recent games may be missing/)).toBeInTheDocument();
		// Listed as the weakest opening; in the table it has no course, so it is not a link.
		expect(screen.getByRole("button", { name: "Sicilian Defense" })).toBeInTheDocument();
		expect(screen.queryByRole("link", { name: /^Sicilian Defense/ })).toBeNull();
		expect(
			screen.getByRole("link", { name: "Italian Game (our course: Italian Game (test))" }),
		).toHaveAttribute("href", "/openings/italian-test");
		expect(
			screen.getByRole("button", { name: "Details for Sicilian Defense as Black" }),
		).toBeInTheDocument();
		expect(
			screen.getByText(/None yet. An opening needs at least 10 games/),
		).toBeInTheDocument();

		const suggestions = screen.getByRole("region", { name: "Train next" });
		expect(within(suggestions).getByText(/In 3 games you played d3/)).toBeInTheDocument();
		expect(within(suggestions).getByRole("link", { name: "Train this line" })).toHaveAttribute(
			"href",
			"/openings/italian-test/train/giuoco-piano?mode=practice",
		);
		expect(screen.getByRole("button", { name: "Check 14 games" })).toBeEnabled();

		const table = screen.getByRole("table");
		expect(within(table).getAllByText("+42 (−21 to +105)").length).toBeGreaterThan(0);
		expect(within(table).getAllByText("No clear difference")).toHaveLength(2);
		expect(within(table).getAllByText("Not checked yet")).toHaveLength(2);
		expect(
			within(table).getAllByText("No clear difference")[0]?.closest(".chip"),
		).toHaveAttribute(
			"title",
			"Can't tell from luck yet: +42 Elo, but it could be anywhere from −21 to +105 Elo.",
		);
	});

	it("expands variations and sorts the table from the keyboard", async () => {
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () => report(),
		});
		const user = userEvent.setup();
		renderRoute("/my-games");
		const expand = await screen.findByRole("button", {
			name: "Show variations of Italian Game as White",
		});
		await user.click(expand);
		expect(expand).toHaveAttribute("aria-expanded", "true");
		expect(
			screen.getByRole("link", { name: "Giuoco Piano (our course: Italian Game (test))" }),
		).toHaveAttribute("href", "/openings/italian-test");
		expect(
			screen.getByRole("button", {
				name: "Details for Italian Game (no variation named) as White",
			}),
		).toBeInTheDocument();

		const header = screen.getByRole("columnheader", { name: /^Opening/ });
		expect(header).toHaveAttribute("aria-sort", "none");
		within(header).getByRole("button").focus();
		await user.keyboard("{Enter}");
		expect(header).toHaveAttribute("aria-sort", "ascending");
	});

	it("previews a named opening's position on hover and focus, and marks each side", async () => {
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () => report(),
		});
		const user = userEvent.setup();
		renderRoute("/my-games");
		const italian = await screen.findByRole("link", { name: /^Italian Game \(our course/ });
		expect(screen.queryByTestId("opening-preview")).toBeNull();
		await user.hover(italian);
		expect(screen.getByTestId("opening-preview")).toHaveTextContent("Italian Game");
		await user.keyboard("{Escape}");
		expect(screen.queryByTestId("opening-preview")).toBeNull();
		await user.unhover(italian);

		// The Sicilian row has no known position, so it shows no preview.
		const table = screen.getByRole("table");
		await user.hover(within(table).getByText("Sicilian Defense"));
		expect(screen.queryByTestId("opening-preview")).toBeNull();
		await user.unhover(within(table).getByText("Sicilian Defense"));

		screen.getByRole("button", { name: "Details for Italian Game as White" }).focus();
		await waitFor(() => {
			expect(screen.getByTestId("opening-preview")).toBeInTheDocument();
		});

		expect(within(table).getByText("White")).toHaveClass("side-badge--white");
		expect(within(table).getByText("Black")).toHaveClass("side-badge--black");
	});

	it("replaces the report with the detail and returns focus to the opener", async () => {
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () => report(),
			"GET /api/my-games/players/test_player/opening": () => DETAIL,
		});
		const user = userEvent.setup();
		const { router } = renderRoute("/my-games");
		const details = await screen.findByRole("button", {
			name: "Details for Italian Game as White",
		});
		await user.click(details);
		const heading = await screen.findByRole("heading", { name: /Italian Game as White/ });
		expect(heading).toHaveFocus();
		expect(screen.queryByRole("table", { name: /Openings you reached/ })).toBeNull();
		expect(screen.queryByRole("region", { name: "Train next" })).toBeNull();

		await user.click(screen.getByRole("button", { name: /Back to all openings/ }));
		expect(await screen.findByRole("table", { name: /Openings you reached/ })).toBeVisible();
		expect(details).toHaveFocus();

		// The browser's Back button closes the detail the same way.
		await user.click(details);
		await screen.findByRole("heading", { name: /Italian Game as White/ });
		await router.navigate(-1);
		await waitFor(() => {
			expect(details).toHaveFocus();
		});
	});

	it("opens an opening from a Train next suggestion", async () => {
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () =>
				report({
					train_next: [
						{
							kind: "needs_work",
							title: "Look at the Sicilian Defense",
							reason: "You score below what the ratings predict.",
							color: "black",
							family: "Sicilian Defense",
							course_id: null,
							line_id: null,
							fen: null,
						},
					],
				}),
			"GET /api/my-games/players/test_player/opening": () => DETAIL,
		});
		const user = userEvent.setup();
		const { router } = renderRoute("/my-games");
		await user.click(await screen.findByRole("button", { name: "Show opening" }));
		expect(router.state.location.search).toContain("family=Sicilian+Defense");
		expect(
			await screen.findByRole("heading", { name: /Sicilian Defense as Black/ }),
		).toHaveFocus();
	});

	it("shows ten openings per page and keeps the page while a detail is open", async () => {
		const families = Array.from({ length: 12 }, (_, index) =>
			row({
				family: `Opening ${String(index + 1).padStart(2, "0")}`,
				stats: stats({ games: 20 - index }),
			}),
		);
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () => report({ openings: families }),
			"GET /api/my-games/players/test_player/opening": () => DETAIL,
		});
		const user = userEvent.setup();
		renderRoute("/my-games");
		const table = await screen.findByRole("table", { name: /Openings you reached/ });
		const pages = screen.getByRole("navigation", { name: "Opening table pages" });
		const bodyRows = () => within(table).getAllByRole("rowheader");
		expect(bodyRows()).toHaveLength(10);
		expect(pages).toHaveTextContent("Page 1 of 2 (openings 1–10 of 12)");
		const previous = within(pages).getByRole("button", { name: /Previous/ });
		const next = within(pages).getByRole("button", { name: /Next/ });
		expect(previous).toHaveAttribute("aria-disabled", "true");

		await user.click(next);
		expect(pages).toHaveTextContent("Page 2 of 2 (openings 11–12 of 12)");
		expect(bodyRows().map((cell) => cell.textContent)).toEqual([
			expect.stringContaining("Opening 11"),
			expect.stringContaining("Opening 12"),
		]);
		// Next stays focusable at the end, so keyboard users do not lose their place.
		expect(next).toHaveAttribute("aria-disabled", "true");
		expect(next).toHaveFocus();
		await user.click(next);
		expect(pages).toHaveTextContent("Page 2 of 2");

		const details = screen.getByRole("button", { name: "Details for Opening 12 as White" });
		await user.click(details);
		await user.click(await screen.findByRole("button", { name: /Back to all openings/ }));
		expect(pages).toHaveTextContent("Page 2 of 2");
		expect(details).toHaveFocus();

		// Sorting starts again on the first page.
		await user.click(within(table).getByRole("button", { name: /^Opening/ }));
		expect(pages).toHaveTextContent("Page 1 of 2");
	});

	it("keeps the page buttons in place on screen when the page changes", async () => {
		const families = Array.from({ length: 12 }, (_, index) =>
			row({ family: `Opening ${String(index + 1).padStart(2, "0")}` }),
		);
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () => report({ openings: families }),
		});
		const user = userEvent.setup();
		renderRoute("/my-games");
		const pages = await screen.findByRole("navigation", { name: "Opening table pages" });
		// jsdom has no layout: pretend the shorter second page moves the buttons up 400 px.
		const tops = [700, 300];
		vi.spyOn(pages, "getBoundingClientRect").mockImplementation(() =>
			DOMRect.fromRect({ y: tops.shift() ?? 300 }),
		);
		const scrollBy = vi.spyOn(window, "scrollBy");

		await user.click(within(pages).getByRole("button", { name: /Next/ }));
		expect(pages).toHaveTextContent("Page 2 of 2");
		expect(scrollBy).toHaveBeenCalledExactlyOnceWith(0, -400);
	});

	it("has no page buttons when every opening fits on one page", async () => {
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () => report(),
		});
		renderRoute("/my-games");
		await screen.findByRole("table", { name: /Openings you reached/ });
		expect(screen.queryByRole("navigation", { name: "Opening table pages" })).toBeNull();
	});

	it("opens an opening with its mistakes, course deviations and games", async () => {
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () => report(),
			"GET /api/my-games/players/test_player/opening": () => DETAIL,
		});
		const user = userEvent.setup();
		const { router } = renderRoute("/my-games");
		await user.click(
			await screen.findByRole("button", { name: "Details for Italian Game as White" }),
		);
		const detail = await screen.findByRole("region", { name: /Italian Game as White/ });
		expect(router.state.location.search).toContain("family=Italian+Game");
		const mistakes = await within(detail).findByRole("list", { name: "Repeated mistakes" });
		expect(within(mistakes).getByRole("button", { pressed: true })).toHaveTextContent(
			"d3 (White's move 4) in 3 games, losing about 2.0 pawns. The engine preferred c3.",
		);
		expect(
			within(detail).getByRole("group", { name: /Position before White's move 4/ }),
		).toBeInTheDocument();
		expect(
			within(detail).getByRole("group", {
				name: "Position of Italian Game, seen from White's side",
			}),
		).toBeInTheDocument();
		expect(within(detail).getByText(/ECO code C50: the classes/)).toBeInTheDocument();
		// The games table leaves out the family the whole view is about.
		expect(within(detail).getByTitle("Italian Game: Giuoco Piano")).toHaveTextContent(
			/^Giuoco Piano$/,
		);
		expect(within(detail).getByRole("link", { name: "Train this line" })).toHaveAttribute(
			"href",
			"/openings/italian-test/train/giuoco-piano?mode=practice",
		);
		expect(within(detail).getByText(/Ideas for side lines/)).toBeInTheDocument();
		expect(within(detail).getByRole("link", { name: /Open on Chess.com/ })).toHaveAttribute(
			"rel",
			"noopener noreferrer",
		);
		expect(detail).not.toHaveTextContent("...");
		await user.click(within(detail).getByRole("button", { name: /Back to all openings/ }));
		await waitFor(() => {
			expect(screen.queryByRole("region", { name: /Italian Game as White/ })).toBeNull();
		});
	});

	it("deletes imported data after confirmation", async () => {
		const { calls } = api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () => report(),
			"DELETE /api/my-games/players/test_player": () => ({ deleted_games: 14 }),
		});
		const user = userEvent.setup();
		renderRoute("/my-games");
		await user.click(await screen.findByRole("button", { name: "Delete imported data…" }));
		const confirm = screen.getByRole("button", { name: "Yes, delete" });
		expect(confirm).toHaveFocus();
		await user.click(confirm);
		await waitFor(() => {
			expect(
				calls.some((call) => call.route === "DELETE /api/my-games/players/test_player"),
			).toBe(true);
		});
	});

	it("explains when no engine is available", async () => {
		api({
			"GET /api/my-games/players": () => [PLAYER_OUT],
			"GET /api/my-games/players/test_player/report": () =>
				report({ analysis: { ...report().analysis, engine_available: false } }),
		});
		renderRoute("/my-games");
		expect(await screen.findByText(/No chess engine is available/)).toBeInTheDocument();
	});
});

describe("formatting", () => {
	it("explains each label", () => {
		expect(describeLabel(stats({ label: "too_few_games" }), 10)).toBe(
			"12 games with ratings; a label needs at least 10.",
		);
		expect(describeLabel(stats({ label: "strong" }), 10)).toMatch(/^Above your rating/);
		expect(describeLabel(stats({ label: "needs_work" }), 10)).toMatch(/^Below your rating/);
	});

	it("formats scores, performance and evaluations", () => {
		expect(formatScore(stats().score)).toBe("58% (31–86%)");
		expect(formatScore({ n: 1, mean: 1, interval: null })).toBe("100%");
		expect(formatRatingDifference(RATING_ESTIMATE)).toBe("+42 (−21 to +105)");
		expect(formatRatingDifference({ n: 3, mean: 0.2, interval: null })).toBe("±0");
		expect(formatRatingDifference({ n: 0, mean: null, interval: null })).toBe("–");
		expect(formatPawns(-200)).toBe("−2.0");
		expect(formatPawns(35)).toBe("+0.4");
		expect(formatPawns(2)).toBe("0.0");
	});
});

describe("sorting the opening table", () => {
	const rows = [
		row({
			family: "B",
			stats: stats({ games: 3, score: { n: 3, mean: 0.9, interval: null } }),
		}),
		row({
			family: "A",
			stats: stats({ games: 9, score: { n: 9, mean: 0.2, interval: null } }),
		}),
		row({
			family: "C",
			stats: stats({ games: 1, score: { n: 0, mean: null, interval: null } }),
		}),
	];

	it("sorts by a column and keeps rows without a value last", () => {
		const families = (sorted: OpeningRow[]) => sorted.map((item) => item.family);
		expect(families(sortRows(rows, { key: "games", direction: "descending" }))).toEqual([
			"A",
			"B",
			"C",
		]);
		expect(families(sortRows(rows, { key: "score", direction: "ascending" }))).toEqual([
			"A",
			"B",
			"C",
		]);
		expect(families(sortRows(rows, { key: "score", direction: "descending" }))).toEqual([
			"B",
			"A",
			"C",
		]);
		expect(families(sortRows(rows, { key: "name", direction: "ascending" }))).toEqual([
			"A",
			"B",
			"C",
		]);
	});

	it("reverses on a second click", () => {
		const first = nextSort({ key: "games", direction: "descending" }, "score");
		expect(first).toEqual({ key: "score", direction: "descending" });
		expect(nextSort(first, "score")).toEqual({ key: "score", direction: "ascending" });
	});
});

describe("paging", () => {
	const items = Array.from({ length: 23 }, (_, index) => index);

	it("cuts a list into pages and numbers the items shown", () => {
		expect(pageOf(items, 1, 10)).toEqual({
			items: [10, 11, 12, 13, 14, 15, 16, 17, 18, 19],
			index: 1,
			count: 3,
			first: 11,
			last: 20,
			total: 23,
		});
		expect(pageOf(items, 2, 10).items).toEqual([20, 21, 22]);
	});

	it("keeps the index within the pages that exist", () => {
		expect(pageOf(items, 9, 10).index).toBe(2);
		expect(pageOf(items, -1, 10).index).toBe(0);
		expect(pageOf([], 0, 10)).toMatchObject({ count: 1, first: 1, last: 0, total: 0 });
	});
});
