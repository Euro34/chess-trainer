import { vi } from "vitest";

/** Replace fetch with one that answers every call with this JSON body and status. */
export function mockFetchJson(body: unknown, status = 200) {
	return vi
		.spyOn(globalThis, "fetch")
		.mockImplementation(() => Promise.resolve(Response.json(body, { status })));
}
