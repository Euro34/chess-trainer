import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { mockApi } from "../test/mockApi";
import { renderRoute } from "../test/renderRoute";

const BASE = {
	version: "0.1.0",
	database: { ok: true, detail: null },
	content: { ok: true, detail: null },
};

/** Health answers with `body`; other routes answer 404, which the pages handle. */
function healthAnswers(body: unknown, status = 200) {
	mockApi({ "GET /api/health": () => ({ status, body }) });
}

describe("ServerStatus", () => {
	it("names the engine when everything works", async () => {
		healthAnswers({
			...BASE,
			status: "ok",
			engine: { available: true, name: "Stockfish 17.1" },
		});
		renderRoute("/");
		expect(await screen.findByText("Server running · Stockfish 17.1")).toBeInTheDocument();
	});

	it("says when the engine is unavailable", async () => {
		healthAnswers({ ...BASE, status: "degraded", engine: { available: false, name: null } });
		renderRoute("/");
		expect(
			await screen.findByText("Server running, chess engine unavailable"),
		).toBeInTheDocument();
	});

	it("reports a server problem from a 503 health response", async () => {
		healthAnswers(
			{
				...BASE,
				status: "error",
				content: { ok: false, detail: "Content directory not found." },
				engine: { available: false, name: null },
			},
			503,
		);
		renderRoute("/");
		expect(await screen.findByText("Server has a problem")).toBeInTheDocument();
	});

	it("reports an unreachable server", async () => {
		vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
		renderRoute("/");
		expect(await screen.findByText("Server unreachable")).toBeInTheDocument();
	});
});
