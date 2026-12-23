import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import { mockFetchJson } from "../test/mockFetch";
import { renderRoute } from "../test/renderRoute";

const HEALTHY = {
	status: "ok",
	version: "0.1.0",
	database: { ok: true, detail: null },
	content: { ok: true, detail: null },
	engine: { available: true, name: "Stockfish 17.1" },
};

beforeEach(() => {
	mockFetchJson(HEALTHY);
});

describe("routes", () => {
	it.each([
		["/", "Dashboard"],
		["/openings", "Openings"],
		["/openings/italian-game-white", "Course"],
		["/openings/italian-game-white/train", "Trainer: Learn"],
		[
			"/openings/italian-game-white/train/giuoco-piano?mode=practice",
			"Trainer: Practice this line",
		],
		["/openings/italian-game-white/mixed", "Mixed practice"],
		["/review", "Review"],
		["/tactics", "Tactics"],
		["/puzzles", "Puzzles"],
		["/endgames", "Endgames"],
		["/settings", "Settings"],
		["/sources", "Sources"],
		["/no/such/page", "Page not found"],
	])("%s shows the %s page", async (path, heading) => {
		renderRoute(path);
		expect(await screen.findByRole("heading", { level: 1, name: heading })).toBeInTheDocument();
	});

	it.each(["/tactics", "/puzzles", "/endgames"])("%s is marked as coming soon", async (path) => {
		renderRoute(path);
		expect(await screen.findByText("Coming soon")).toBeInTheDocument();
	});

	it("passes the course and line from the URL to the trainer", async () => {
		renderRoute("/openings/italian-game-white/train/giuoco-piano");
		expect(await screen.findByText("italian-game-white")).toBeInTheDocument();
		expect(screen.getByText("giuoco-piano")).toBeInTheDocument();
	});

	it("falls back to Learn for an unknown mode", async () => {
		renderRoute("/openings/italian-game-white/train?mode=bogus");
		expect(
			await screen.findByRole("heading", { level: 1, name: "Trainer: Learn" }),
		).toBeInTheDocument();
	});
});

describe("navigation", () => {
	it("moves between pages and marks the current one", async () => {
		const user = userEvent.setup();
		const { router } = renderRoute("/");
		const nav = screen.getByRole("navigation", { name: "Main" });

		await user.click(within(nav).getByRole("link", { name: "Openings" }));

		expect(router.state.location.pathname).toBe("/openings");
		expect(within(nav).getByRole("link", { name: "Openings" })).toHaveAttribute(
			"aria-current",
			"page",
		);
		expect(within(nav).getByRole("link", { name: "Dashboard" })).not.toHaveAttribute(
			"aria-current",
		);
	});

	it("offers a skip link to the main content", () => {
		renderRoute("/");
		expect(screen.getByRole("link", { name: "Skip to content" })).toHaveAttribute(
			"href",
			"#main",
		);
	});
});
