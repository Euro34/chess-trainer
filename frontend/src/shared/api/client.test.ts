import { describe, expect, it, vi } from "vitest";

import { mockFetchJson } from "../../test/mockFetch";
import { ApiError, apiGet } from "./client";

describe("apiGet", () => {
	it("returns the JSON body on success", async () => {
		const fetchSpy = mockFetchJson({ value: 1 });
		await expect(apiGet("/thing")).resolves.toEqual({ value: 1 });
		expect(fetchSpy.mock.calls[0]?.[0]).toBe("/api/thing");
	});

	it("turns the shared error format into an ApiError", async () => {
		mockFetchJson({ error: { code: "not_found", message: "Not Found", details: null } }, 404);
		const error: unknown = await apiGet("/missing").catch((caught: unknown) => caught);
		expect(error).toBeInstanceOf(ApiError);
		expect(error).toMatchObject({ status: 404, code: "not_found", message: "Not Found" });
	});

	it("handles a failure body that is not in the shared format", async () => {
		vi.spyOn(globalThis, "fetch").mockResolvedValue(
			new Response("<html>Bad gateway</html>", { status: 502 }),
		);
		await expect(apiGet("/thing")).rejects.toMatchObject({
			status: 502,
			code: "unexpected_response",
		});
	});

	it("reports a network failure", async () => {
		vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
		await expect(apiGet("/thing")).rejects.toMatchObject({ status: 0, code: "network_error" });
	});

	it("returns the body for an accepted failure status", async () => {
		mockFetchJson({ status: "error" }, 503);
		await expect(apiGet("/health", { acceptStatuses: [503] })).resolves.toEqual({
			status: "error",
		});
	});
});
