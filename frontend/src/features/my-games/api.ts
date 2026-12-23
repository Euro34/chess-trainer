import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiDelete, apiGet, apiPost } from "../../shared/api/client";
import type { components } from "../../shared/api/schema";

type Schemas = components["schemas"];
export type ImportIn = Schemas["ImportIn"];
export type JobOut = Schemas["JobOut"];
export type CurrentJob = Schemas["CurrentJob"];
export type PlayerOut = Schemas["PlayerOut"];
export type ReportOut = Schemas["ReportOut"];
export type OpeningRow = Schemas["OpeningRowOut"];
export type OpeningDetail = Schemas["OpeningDetailOut"];
export type ResultStats = Schemas["ResultStatsOut"];
export type Estimate = Schemas["EstimateOut"];
export type TrainSuggestion = Schemas["TrainSuggestionOut"];
export type SkipCount = Schemas["SkipCount"];
export type TimeClass = Schemas["TimeClassCount"]["time_class"];
export type TimeClassFilter = ImportIn["time_class"];
export type ImportCount = NonNullable<ImportIn["count"]>;
export type DeleteResult = Schemas["DeleteResult"];
export type Color = OpeningRow["color"];

const KEY = ["my-games"];
// A running job is polled this often; nothing is polled while no job runs.
const JOB_POLL_MS = 1000;

export interface OpeningSelection {
	color: Color;
	family: string;
	/** Undefined: the whole family. Empty string: games named by the family only. */
	variation?: string | undefined;
}

/** Opens an opening's detail; `opener` gets focus back when the detail closes. */
export type SelectOpening = (selection: OpeningSelection, opener: HTMLElement) => void;

function playerPath(username: string): string {
	return `/my-games/players/${encodeURIComponent(username)}`;
}

function query(params: Record<string, string | undefined>): string {
	const search = new URLSearchParams();
	for (const [name, value] of Object.entries(params)) {
		if (value !== undefined) {
			search.set(name, value);
		}
	}
	const text = search.toString();
	return text ? `?${text}` : "";
}

export function usePlayers() {
	return useQuery({
		queryKey: [...KEY, "players"],
		queryFn: ({ signal }) => apiGet<PlayerOut[]>("/my-games/players", { signal }),
	});
}

/** The running or last job; polled only while it runs. */
export function useCurrentJob() {
	return useQuery({
		queryKey: [...KEY, "job"],
		queryFn: ({ signal }) => apiGet<CurrentJob>("/my-games/jobs/current", { signal }),
		refetchInterval: (current) =>
			current.state.data?.job?.status === "running" ? JOB_POLL_MS : false,
	});
}

export function useReport(username: string | undefined, timeClass: TimeClass | undefined) {
	return useQuery({
		queryKey: [...KEY, "report", username, timeClass],
		queryFn: ({ signal }) =>
			apiGet<ReportOut>(
				`${playerPath(username ?? "")}/report${query({ time_class: timeClass })}`,
				{ signal },
			),
		enabled: username !== undefined,
	});
}

export function useOpening(
	username: string,
	selection: OpeningSelection,
	timeClass: TimeClass | undefined,
) {
	return useQuery({
		queryKey: [...KEY, "opening", username, selection, timeClass],
		queryFn: ({ signal }) =>
			apiGet<OpeningDetail>(
				`${playerPath(username)}/opening${query({
					color: selection.color,
					family: selection.family,
					variation: selection.variation,
					time_class: timeClass,
				})}`,
				{ signal },
			),
	});
}

/** Starting a job refreshes the job query so polling begins. */
function useStartJob<T>(start: (input: T) => Promise<JobOut>) {
	const client = useQueryClient();
	return useMutation({
		mutationFn: start,
		onSuccess: (job) => {
			client.setQueryData<CurrentJob>([...KEY, "job"], { job });
		},
	});
}

export function useStartImport() {
	return useStartJob((request: ImportIn) => apiPost<JobOut>("/my-games/imports", request));
}

export function useStartAnalysis() {
	return useStartJob((username: string) =>
		apiPost<JobOut>(`${playerPath(username)}/analysis`, {}),
	);
}

export function useCancelJob() {
	const client = useQueryClient();
	return useMutation({
		mutationFn: (jobId: number) =>
			apiPost<JobOut>(`/my-games/jobs/${String(jobId)}/cancel`, {}),
		onSuccess: (job) => {
			client.setQueryData<CurrentJob>([...KEY, "job"], { job });
		},
	});
}

export function useDeletePlayer() {
	const client = useQueryClient();
	return useMutation({
		mutationFn: (username: string) => apiDelete<DeleteResult>(playerPath(username)),
		onSuccess: () => client.invalidateQueries({ queryKey: KEY }),
	});
}

/** After a job finishes, everything it may have changed is loaded again (except the job). */
export function useRefreshAfterJob() {
	const client = useQueryClient();
	return () =>
		client.invalidateQueries({
			queryKey: KEY,
			predicate: (item) => item.queryKey[1] !== "job",
		});
}
