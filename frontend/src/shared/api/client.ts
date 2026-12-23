import type { components } from "./schema";

type ErrorBody = components["schemas"]["ErrorBody"];

const API_BASE = "/api";

/** A failed API call, carrying the backend's stable error code. */
export class ApiError extends Error {
	readonly status: number;
	readonly code: string;
	readonly details: unknown;

	constructor(status: number, body: ErrorBody) {
		super(body.message);
		this.name = "ApiError";
		this.status = status;
		this.code = body.code;
		this.details = body.details;
	}
}

function isErrorEnvelope(value: unknown): value is { error: ErrorBody } {
	if (typeof value !== "object" || value === null || !("error" in value)) {
		return false;
	}
	const { error } = value;
	return (
		typeof error === "object" &&
		error !== null &&
		typeof (error as ErrorBody).code === "string" &&
		typeof (error as ErrorBody).message === "string"
	);
}

async function readJson(response: Response): Promise<unknown> {
	try {
		return await response.json();
	} catch {
		return undefined;
	}
}

/**
 * GET a JSON resource from the backend.
 * Some endpoints (health) send a useful body with a failure status, so callers may accept it.
 */
export async function apiGet<T>(
	path: string,
	options: { acceptStatuses?: readonly number[]; signal?: AbortSignal } = {},
): Promise<T> {
	let response: Response;
	try {
		response = await fetch(`${API_BASE}${path}`, {
			headers: { Accept: "application/json" },
			signal: options.signal ?? null,
		});
	} catch {
		throw new ApiError(0, {
			code: "network_error",
			message: "The server could not be reached.",
		});
	}

	const body = await readJson(response);
	if (response.ok || options.acceptStatuses?.includes(response.status)) {
		return body as T;
	}
	if (isErrorEnvelope(body)) {
		throw new ApiError(response.status, body.error);
	}
	throw new ApiError(response.status, {
		code: "unexpected_response",
		message: `The server answered with status ${String(response.status)}.`,
	});
}
