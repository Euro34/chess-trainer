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

interface RequestOptions {
	/** Statuses whose body is still returned (health sends a useful body with 503). */
	acceptStatuses?: readonly number[];
	signal?: AbortSignal;
}

async function request<T>(path: string, init: RequestInit, options: RequestOptions): Promise<T> {
	let response: Response;
	try {
		response = await fetch(`${API_BASE}${path}`, { ...init, signal: options.signal ?? null });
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

/** GET a JSON resource from the backend. */
export function apiGet<T>(path: string, options: RequestOptions = {}): Promise<T> {
	return request<T>(path, { headers: { Accept: "application/json" } }, options);
}

/** POST a JSON body to the backend and read the JSON answer. */
export function apiPost<T>(path: string, body: unknown, options: RequestOptions = {}): Promise<T> {
	return request<T>(
		path,
		{
			method: "POST",
			headers: { Accept: "application/json", "Content-Type": "application/json" },
			body: JSON.stringify(body),
		},
		options,
	);
}

export function apiPut<T>(path: string, body: unknown, options: RequestOptions = {}): Promise<T> {
	return request<T>(
		path,
		{
			method: "PUT",
			headers: { Accept: "application/json", "Content-Type": "application/json" },
			body: JSON.stringify(body),
		},
		options,
	);
}

export function apiDelete<T>(path: string, options: RequestOptions = {}): Promise<T> {
	return request<T>(path, { method: "DELETE", headers: { Accept: "application/json" } }, options);
}
