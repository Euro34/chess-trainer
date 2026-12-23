import { vi } from "vitest";

/**
 * Answers one API call with a JSON body (status 200), or with `{ status, body }` to set the
 * status.
 */
export type ApiHandler = (body: unknown) => unknown;

interface WithStatus {
	status: number;
	body: unknown;
}

function hasStatus(reply: unknown): reply is WithStatus {
	return typeof reply === "object" && reply !== null && "status" in reply && "body" in reply;
}

/**
 * Replace fetch with a router: keys are "GET /api/..." or "POST /api/...". A handler gets the
 * parsed request body. Unknown routes answer 404 in the backend's error format.
 */
export function mockApi(routes: Record<string, ApiHandler>) {
	const calls: { route: string; body: unknown }[] = [];
	const spy = vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
		const url =
			typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
		const path = new URL(url, "http://localhost").pathname;
		const route = `${init?.method ?? "GET"} ${path}`;
		const body: unknown = typeof init?.body === "string" ? JSON.parse(init.body) : undefined;
		calls.push({ route, body });
		const handler = routes[route];
		const reply: unknown = handler
			? handler(body)
			: {
					status: 404,
					body: { error: { code: "not_found", message: `No mock for ${route}` } },
				};
		const { status, body: json } = hasStatus(reply) ? reply : { status: 200, body: reply };
		return Promise.resolve(Response.json(json, { status }));
	});
	return { spy, calls };
}
