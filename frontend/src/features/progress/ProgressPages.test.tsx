import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { attemptOut, COURSE, HEALTHY, itemProgress, SETTINGS, summary } from "../../test/fixtures";
import { type ApiHandler, mockApi } from "../../test/mockApi";
import { renderRoute } from "../../test/renderRoute";

const SOON = new Date(Date.now() + 10 * 60_000).toISOString();
const PAST = new Date(Date.now() - 60_000).toISOString();

function api(routes: Record<string, ApiHandler>) {
	return mockApi({
		"GET /api/health": () => HEALTHY,
		"GET /api/settings": () => SETTINGS,
		...routes,
	});
}

describe("DashboardPage", () => {
	it("shows what is due, where to continue and recent results", async () => {
		api({
			"GET /api/progress/summary": () =>
				summary({
					items: [itemProgress({ status: "due", due: PAST })],
					due_count: 1,
					learned_count: 1,
					recent: [attemptOut({ mistakes: 2, rating: "hard" })],
				}),
		});
		renderRoute("/");
		expect(await screen.findByRole("link", { name: "Start review" })).toHaveAttribute(
			"href",
			"/review",
		);
		expect(screen.getByRole("link", { name: "Open course" })).toHaveAttribute(
			"href",
			"/openings/italian-test",
		);
		const recent = screen.getByRole("list", { name: "Recent results" });
		expect(within(recent).getByText("2 mistakes")).toBeInTheDocument();
		expect(within(recent).getByText("Hard")).toBeInTheDocument();
	});

	it("shows the rating of each side that has one, with its history", async () => {
		api({
			"GET /api/progress/summary": () => summary(),
			"GET /api/progress/ratings": () => [
				{
					item_type: "random_opening",
					item_id: "black",
					rating: 1177,
					start_rating: 1200,
					games: 2,
					history: [
						{ rating: 1223, score: 1, completed_at: PAST },
						{ rating: 1177, score: 0.2, completed_at: PAST },
					],
				},
			],
		});
		renderRoute("/");
		expect(await screen.findByRole("heading", { name: "Rating as Black" })).toBeVisible();
		expect(screen.getByText("1177")).toBeVisible();
		expect(
			screen.getByRole("img", {
				name: /last 2 rated games, between 1177 and 1223, now 1177/,
			}),
		).toBeVisible();
		expect(screen.queryByText("Rating as White")).not.toBeInTheDocument();
	});

	it("helps a new user get started", async () => {
		api({ "GET /api/progress/summary": () => summary() });
		renderRoute("/");
		expect(await screen.findByRole("link", { name: "Browse openings" })).toBeInTheDocument();
		expect(screen.getByText(/Nothing is due/)).toBeInTheDocument();
		expect(screen.getByText(/No attempts yet/)).toBeInTheDocument();
	});
});

describe("ReviewPage", () => {
	it("lists due lines and starts with the earliest", async () => {
		api({
			"GET /api/progress/review-queue": () => ({
				items: [itemProgress({ status: "due", due: PAST })],
				next_due_at: null,
			}),
		});
		renderRoute("/review");
		expect(await screen.findByRole("link", { name: "Start review" })).toHaveAttribute(
			"href",
			"/openings/italian-test/train/giuoco-piano?mode=review",
		);
		expect(screen.getByRole("list", { name: "Due lines" })).toHaveTextContent("Giuoco Piano");
	});

	it("says when the next line comes due", async () => {
		api({ "GET /api/progress/review-queue": () => ({ items: [], next_due_at: SOON }) });
		renderRoute("/review");
		expect(await screen.findByText(/comes due in 10 minutes/)).toBeInTheDocument();
	});
});

describe("SettingsPage", () => {
	it("saves a board theme", async () => {
		// The server keeps what was saved, so the refetch after saving returns it.
		let stored: unknown = SETTINGS;
		const { calls } = api({
			"GET /api/settings": () => stored,
			"PUT /api/settings": (body) => {
				stored = body;
				return body;
			},
		});
		renderRoute("/settings");
		await userEvent.setup().click(await screen.findByRole("radio", { name: "Brown" }));
		expect(calls.find((call) => call.route === "PUT /api/settings")?.body).toEqual({
			...SETTINGS,
			board_theme: "brown",
		});
		await waitFor(() => {
			expect(document.documentElement.dataset.boardTheme).toBe("brown");
		});
	});

	it("asks for confirmation before resetting progress", async () => {
		const { calls } = api({
			"DELETE /api/progress": () => ({
				deleted_attempts: 3,
				deleted_reviews: 2,
				deleted_rated_games: 1,
			}),
		});
		renderRoute("/settings");
		const user = userEvent.setup();
		await user.click(await screen.findByRole("button", { name: "Reset progress…" }));
		expect(calls.some((call) => call.route === "DELETE /api/progress")).toBe(false);
		const confirm = screen.getByRole("button", { name: "Yes, delete all progress" });
		expect(confirm).toHaveFocus();

		await user.click(screen.getByRole("button", { name: "Cancel" }));
		expect(calls.some((call) => call.route === "DELETE /api/progress")).toBe(false);

		await user.click(screen.getByRole("button", { name: "Reset progress…" }));
		await user.click(screen.getByRole("button", { name: "Yes, delete all progress" }));
		expect(await screen.findByText(/Deleted/, { selector: "[role=status]" })).toHaveTextContent(
			"Deleted 3 attempts, 2 review schedules and 1 rated games.",
		);
	});
});

describe("SourcesPage", () => {
	it("lists sources with licences and the text counts", async () => {
		api({
			"GET /api/sources": () => ({
				sources: [
					{
						id: "wikibooks-chess-opening-theory",
						name: "Wikibooks: Chess Opening Theory",
						url: "https://en.wikibooks.org/wiki/Chess_Opening_Theory",
						license: "CC BY-SA 4.0",
						license_url: "https://creativecommons.org/licenses/by-sa/4.0/",
						checked_at: "2026-12-22",
						used_for: ["moves", "explanations"],
						sourced_text_count: 26,
					},
				],
				courses: [
					{ course_id: "italian-test", course_name: "Italian Game", sourced: 26, ai: 12 },
				],
				total_sourced: 26,
				total_ai: 12,
			}),
		});
		renderRoute("/sources");
		const card = (await screen.findByText("Wikibooks: Chess Opening Theory")).closest("li");
		expect(card).toHaveTextContent("Licence: CC BY-SA 4.0");
		expect(card).toHaveTextContent("26 sourced texts");
		const row = screen.getByRole("row", { name: /Italian Game/ });
		expect(row).toHaveTextContent("2612");
	});
});

describe("Course progress", () => {
	it("shows line status and lines learned", async () => {
		api({
			"GET /api/openings/courses/italian-test": () => COURSE,
			"GET /api/progress/summary": () =>
				summary({
					items: [
						itemProgress(),
						itemProgress({
							item_id: "italian-test/two-knights",
							title: "Two Knights",
							status: "due",
							learned: false,
							due: PAST,
						}),
					],
				}),
		});
		renderRoute("/openings/italian-test");
		expect(await screen.findByText("Learned")).toBeInTheDocument();
		expect(screen.getByText("Due")).toBeInTheDocument();
		expect(screen.getByText(/of/, { selector: ".chip" })).toHaveTextContent(
			"1 of 2 lines learned",
		);
		expect(screen.getByRole("link", { name: "Mixed practice" })).toHaveAttribute(
			"href",
			"/openings/italian-test/mixed",
		);
	});
});
