import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useCallback } from "react";

import { apiDelete, apiGet, apiPost } from "../../shared/api/client";
import type { components } from "../../shared/api/schema";

type Schemas = components["schemas"];
export type AttemptIn = Schemas["AttemptIn"];
export type AttemptOut = Schemas["AttemptOut"];
export type AttemptResult = Schemas["AttemptResult"];
export type ItemProgress = Schemas["ItemProgressOut"];
export type ItemStatus = ItemProgress["status"];
export type ProgressSummary = Schemas["ProgressSummary"];
export type ReviewQueue = Schemas["ReviewQueue"];
export type Rating = Schemas["RatingOut"];
export type ResetResult = Schemas["ResetResult"];

export const OPENING_LINE = "opening_line";
const PROGRESS_KEY = ["progress"];
// Reviews come due as time passes, so open pages check again now and then.
const PROGRESS_REFRESH_MS = 60_000;

/** The progress item id of an opening line, as the backend defines it. */
export function openingLineId(courseId: string, lineId: string): string {
	return `${courseId}/${lineId}`;
}

/** The course and line of an opening-line item id. */
export function splitOpeningLineId(itemId: string): { courseId: string; lineId: string } {
	const [courseId = "", ...rest] = itemId.split("/");
	return { courseId, lineId: rest.join("/") };
}

export function useProgressSummary() {
	return useQuery({
		queryKey: [...PROGRESS_KEY, "summary"],
		queryFn: ({ signal }) => apiGet<ProgressSummary>("/progress/summary", { signal }),
		refetchInterval: PROGRESS_REFRESH_MS,
	});
}

export function useReviewQueue() {
	return useQuery({
		queryKey: [...PROGRESS_KEY, "review-queue"],
		queryFn: ({ signal }) => apiGet<ReviewQueue>("/progress/review-queue", { signal }),
		refetchInterval: PROGRESS_REFRESH_MS,
	});
}

/** What the random opening player's ratings are filed under; the item id is the side. */
const RANDOM_OPENING = "random_opening";

/** The user's rating as White and as Black, where there is one. */
export function useOpeningRatings() {
	return useQuery({
		queryKey: [...PROGRESS_KEY, "ratings"],
		queryFn: ({ signal }) => apiGet<Rating[]>("/progress/ratings", { signal }),
		select: (ratings) => {
			const own = ratings.filter((rating) => rating.item_type === RANDOM_OPENING);
			return {
				white: own.find((rating) => rating.item_id === "white"),
				black: own.find((rating) => rating.item_id === "black"),
			};
		},
	});
}

/** For a change made through another module's endpoint, such as a rated game. */
export function useRefreshProgress() {
	const client = useQueryClient();
	return useCallback(() => client.invalidateQueries({ queryKey: PROGRESS_KEY }), [client]);
}

/** Record a finished attempt; summaries and the review queue are refreshed afterwards. */
export function useRecordAttempt() {
	const client = useQueryClient();
	return useMutation({
		mutationFn: (attempt: AttemptIn) => apiPost<AttemptResult>("/progress/attempts", attempt),
		onSuccess: () => client.invalidateQueries({ queryKey: PROGRESS_KEY }),
	});
}

export function useResetProgress() {
	const client = useQueryClient();
	return useMutation({
		mutationFn: () => apiDelete<ResetResult>("/progress"),
		onSuccess: () => client.invalidateQueries({ queryKey: PROGRESS_KEY }),
	});
}

/** Progress of an item by id, from a summary. */
export function progressById(summary: ProgressSummary | undefined): Map<string, ItemProgress> {
	return new Map((summary?.items ?? []).map((item) => [item.item_id, item]));
}

export const STATUS_LABELS: Record<ItemStatus, string> = {
	new: "New",
	learning: "Learning",
	due: "Due",
	learned: "Learned",
};
