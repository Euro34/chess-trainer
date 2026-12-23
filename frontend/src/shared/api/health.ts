import { useQuery } from "@tanstack/react-query";

import { apiGet } from "./client";
import type { components } from "./schema";

export type HealthResponse = components["schemas"]["HealthResponse"];

const HEALTH_REFRESH_MS = 60_000;
const SERVICE_UNAVAILABLE = 503;

/** The backend's health, refreshed in the background. */
export function useHealth() {
	return useQuery({
		queryKey: ["health"],
		queryFn: ({ signal }) =>
			apiGet<HealthResponse>("/health", { acceptStatuses: [SERVICE_UNAVAILABLE], signal }),
		refetchInterval: HEALTH_REFRESH_MS,
	});
}
