import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { COURSE, HEALTHY } from "../../test/fixtures";
import { mockApi } from "../../test/mockApi";
import { renderRoute } from "../../test/renderRoute";

const BLACK_COURSE = {
	...COURSE,
	id: "sicilian-test",
	name: "Sicilian (test)",
	side: "black" as const,
	eco_codes: ["B90"],
};

function api(courses: unknown[] = [COURSE, BLACK_COURSE]) {
	return mockApi({
		"GET /api/health": () => HEALTHY,
		"GET /api/openings/courses": () => courses,
		"GET /api/openings/courses/italian-test": () => COURSE,
	});
}

describe("CourseListPage", () => {
	it("lists courses and filters them by side", async () => {
		api();
		renderRoute("/openings");
		// The whole card is the link; its name starts with the course name.
		const italian = await screen.findByRole("link", { name: /^Italian Game \(test\)/ });
		expect(italian).toHaveAttribute("href", "/openings/italian-test");
		// ECO codes are shown on the course page only (searching by code still works).
		expect(within(italian).queryByText("C50")).not.toBeInTheDocument();
		expect(within(italian).getByText("White")).toBeInTheDocument();
		expect(screen.getByRole("link", { name: /^Sicilian \(test\)/ })).toBeInTheDocument();

		const whiteGroup = screen.getByRole("region", { name: "For White" });
		const blackGroup = screen.getByRole("region", { name: "For Black" });
		expect(whiteGroup).toContainElement(italian);
		expect(within(blackGroup).getByText("Black", { exact: true })).toBeInTheDocument();

		const filter = screen.getByRole("group", { name: "Courses for" });
		await userEvent.setup().click(within(filter).getByLabelText("Black"));
		expect(screen.queryByRole("region", { name: "For White" })).not.toBeInTheDocument();
		expect(
			screen.queryByRole("link", { name: /^Italian Game \(test\)/ }),
		).not.toBeInTheDocument();
		expect(screen.getByRole("link", { name: /^Sicilian \(test\)/ })).toBeInTheDocument();
	});

	it("searches by name and by ECO code", async () => {
		api();
		renderRoute("/openings");
		const search = await screen.findByLabelText("Search");
		const user = userEvent.setup();
		await user.type(search, "b90");
		expect(
			screen.queryByRole("link", { name: /^Italian Game \(test\)/ }),
		).not.toBeInTheDocument();
		await user.clear(search);
		await user.type(search, "zzz");
		expect(screen.getByText("No course matches these filters.")).toBeInTheDocument();
	});

	it("says when no courses are installed", async () => {
		api([]);
		renderRoute("/openings");
		expect(await screen.findByText("No courses are installed yet.")).toBeInTheDocument();
	});
});

describe("CoursePage", () => {
	it("shows the summary with its provenance and the line tree", async () => {
		api();
		renderRoute("/openings/italian-test");
		expect(
			await screen.findByRole("heading", { level: 1, name: "Italian Game (test)" }),
		).toBeInTheDocument();
		expect(screen.getByText("A test course.")).toBeInTheDocument();
		expect(screen.getByText("AI-written")).toBeInTheDocument();
		expect(
			screen.getByRole("group", { name: "Where the course starts, seen from White's side" }),
		).toBeInTheDocument();
		expect(screen.getByText("C50").closest(".chip")).toHaveAttribute(
			"title",
			expect.stringContaining("Encyclopaedia of Chess Openings"),
		);
		expect(screen.getByRole("link", { name: "Back to Openings" })).toHaveAttribute(
			"href",
			"/openings",
		);
		expect(screen.getByText("Main line")).toBeInTheDocument();
		expect(screen.getByRole("link", { name: "View Two Knights" })).toHaveAttribute(
			"href",
			"/openings/italian-test/train/two-knights?mode=view",
		);
		expect(screen.getByRole("link", { name: "Practice Two Knights" })).toHaveAttribute(
			"href",
			"/openings/italian-test/train/two-knights?mode=practice",
		);
		const nested = screen.getByText("Two Knights").closest("ul");
		expect(
			nested && within(nested).getByText("Branches at Black's move 1: e5"),
		).toBeInTheDocument();
		expect(document.body).not.toHaveTextContent("...");
	});

	it("reports an unknown course", async () => {
		api();
		renderRoute("/openings/nope");
		expect(await screen.findByText("This course does not exist.")).toBeInTheDocument();
	});
});
