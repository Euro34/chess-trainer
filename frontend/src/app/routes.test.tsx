import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it } from "vitest";

import { COURSE, HEALTHY, LINE } from "../test/fixtures";
import { mockApi } from "../test/mockApi";
import { renderRoute } from "../test/renderRoute";

beforeEach(() => {
	mockApi({
		"GET /api/health": () => HEALTHY,
		"GET /api/openings/courses": () => [COURSE],
		"GET /api/openings/courses/italian-test": () => COURSE,
		"GET /api/openings/courses/italian-test/lines/giuoco-piano": () => LINE,
	});
});

describe("routes", () => {
	it.each([
		["/", "Dashboard"],
		["/openings", "Openings"],
		["/openings/italian-test", "Italian Game (test)"],
		["/openings/italian-test/train", "Trainer: Learn"],
		["/openings/italian-test/train/giuoco-piano?mode=practice", "Trainer: Practice this line"],
		["/openings/italian-test/mixed", "Mixed practice"],
		["/openings/play", "Random opening"],
		["/review", "Review"],
		["/my-games", "My Games"],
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

	it("loads the line named in the URL", async () => {
		renderRoute("/openings/italian-test/train/giuoco-piano");
		expect(
			await screen.findByRole("heading", { level: 2, name: "Giuoco Piano" }),
		).toBeInTheDocument();
	});

	it("starts with the main line when the URL names none", async () => {
		renderRoute("/openings/italian-test/train");
		expect(
			await screen.findByRole("heading", { level: 2, name: "Giuoco Piano" }),
		).toBeInTheDocument();
	});

	it("falls back to Learn for an unknown mode", async () => {
		renderRoute("/openings/italian-test/train?mode=bogus");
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
