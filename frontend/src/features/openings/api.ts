import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiDelete, apiGet, apiPost } from "../../shared/api/client";
import type { components } from "../../shared/api/schema";

type Schemas = components["schemas"];
export type CourseListItem = Schemas["CourseListItem"];
export type CourseDetail = Schemas["CourseDetail"];
export type LineListItem = Schemas["LineListItem"];
export type LineDetail = Schemas["LineDetail"];
export type MoveOut = Schemas["MoveOut"];
export type NoteOut = Schemas["NoteOut"];
export type TextOut = Schemas["TextOut"];
export type Provenance = TextOut["provenance"];
export type EngineOut = Schemas["EngineOut"];
export type JudgeMoveRequest = Schemas["JudgeMoveRequest"];
export type JudgeMoveResponse = Schemas["JudgeMoveResponse"];
export type JudgeResult = JudgeMoveResponse["result"];
export type TrainingPosition = Schemas["TrainingPosition"];
export type TrainingProgress = Schemas["TrainingProgress"];
export type OpponentMoveResponse = Schemas["OpponentMoveResponse"];
export type SurpriseFrequency = NonNullable<PlayPosition["surprise"]>;
export type PlayPosition = Schemas["PlayPosition"];
export type PlayMoveRequest = Schemas["PlayMoveRequest"];
export type PlayMoveResponse = Schemas["PlayMoveResponse"];
export type PlayProgress = Schemas["PlayProgress"];
export type PlayHintRequest = Schemas["PlayHintRequest"];
export type PlayHint = Schemas["PlayHint"];
export type OpeningRef = Schemas["OpeningRef"];
export type PlayQuiz = Schemas["PlayQuiz"];
export type PlayGradeRequest = Schemas["PlayGradeRequest"];
export type PlayGradeResponse = Schemas["PlayGradeResponse"];
export type EvaluationBand = PlayGradeRequest["evaluation"];
export type PlayMode = NonNullable<PlayPosition["mode"]>;
export type BlockedReplies = NonNullable<PlayPosition["blocked"]>;
export type PlayReview = Schemas["PlayReview"];
export type TheoryMove = Schemas["TheoryMove"];
export type ReviewedMove = Schemas["ReviewedMove"];
export type ReviewVerdict = NonNullable<ReviewedMove["verdict"]>;
export type SurpriseOut = Schemas["SurpriseOut"];
export type RatedGameRequest = Schemas["RatedGameRequest"];
export type RatedGameResult = Schemas["RatedGameResult"];
export type BlockOut = Schemas["BlockOut"];
export type BlockRequest = Schemas["BlockRequest"];
export type Advantage = PlayQuiz["advantages"][number];
export type TrapInfo = Schemas["TrapInfo"];
export type PositionTheory = Schemas["PositionTheory"];
export type AnalysisRequest = Schemas["AnalysisRequest"];

// Content changes only when the server restarts, so it never goes stale during a session.
const CONTENT_STALE_TIME = Infinity;

export function useCourses() {
	return useQuery({
		queryKey: ["courses"],
		queryFn: ({ signal }) => apiGet<CourseListItem[]>("/openings/courses", { signal }),
		staleTime: CONTENT_STALE_TIME,
	});
}

export function useCourse(courseId: string) {
	return useQuery({
		queryKey: ["courses", courseId],
		queryFn: ({ signal }) =>
			apiGet<CourseDetail>(`/openings/courses/${encodeURIComponent(courseId)}`, { signal }),
		staleTime: CONTENT_STALE_TIME,
	});
}

export function useLine(courseId: string, lineId: string | undefined) {
	return useQuery({
		queryKey: ["courses", courseId, "lines", lineId],
		queryFn: ({ signal }) =>
			apiGet<LineDetail>(
				`/openings/courses/${encodeURIComponent(courseId)}/lines/${encodeURIComponent(lineId ?? "")}`,
				{ signal },
			),
		enabled: lineId !== undefined,
		staleTime: CONTENT_STALE_TIME,
	});
}

export function judgeMove(request: JudgeMoveRequest): Promise<JudgeMoveResponse> {
	return apiPost<JudgeMoveResponse>("/openings/judge-move", request);
}

export function requestOpponentMove(request: TrainingPosition): Promise<OpponentMoveResponse> {
	return apiPost<OpponentMoveResponse>("/openings/opponent-move", request);
}

/** The random opening player: the bot's first move when the user plays Black. */
export function requestPlayOpponentMove(position: PlayPosition): Promise<PlayProgress> {
	return apiPost<PlayProgress>("/openings/play/opponent-move", position);
}

export function judgePlayMove(request: PlayMoveRequest): Promise<PlayMoveResponse> {
	return apiPost<PlayMoveResponse>("/openings/play/judge-move", request);
}

export function requestPlayHint(request: PlayHintRequest): Promise<PlayHint> {
	return apiPost<PlayHint>("/openings/play/hint", request);
}

export function gradePlay(request: PlayGradeRequest): Promise<PlayGradeResponse> {
	return apiPost<PlayGradeResponse>("/openings/play/grade", request);
}

export function reviewPlay(position: PlayPosition): Promise<PlayReview> {
	return apiPost<PlayReview>("/openings/play/review", position);
}

/** Rate a finished game. Sending the same game again repeats the answer. */
export function ratePlay(request: RatedGameRequest): Promise<RatedGameResult> {
	return apiPost<RatedGameResult>("/openings/play/rated-games", request);
}

/** What courses, the opening table and traps know about a position. */
export function usePositionTheory(request: AnalysisRequest) {
	return useQuery({
		queryKey: ["analysis-theory", request],
		queryFn: ({ signal }) =>
			apiPost<PositionTheory>("/openings/analysis/theory", request, { signal }),
		staleTime: CONTENT_STALE_TIME,
	});
}

/** The verdict on the last move; at the start position there is none. */
export function useMoveCheck(request: AnalysisRequest, enabled: boolean) {
	return useQuery({
		queryKey: ["analysis-move", request],
		queryFn: ({ signal }) =>
			apiPost<ReviewedMove>("/openings/analysis/move", request, { signal }),
		enabled: enabled && request.moves.length > 0,
		staleTime: CONTENT_STALE_TIME,
	});
}

const BLOCKS_KEY = ["play-blocks"];

/** The replies and openings the bot must not play. */
export function useBlocks() {
	return useQuery({
		queryKey: BLOCKS_KEY,
		queryFn: ({ signal }) => apiGet<BlockOut[]>("/openings/play/blocks", { signal }),
	});
}

export function useAddBlock() {
	const client = useQueryClient();
	return useMutation({
		mutationFn: (request: BlockRequest) => apiPost<BlockOut>("/openings/play/blocks", request),
		onSuccess: () => client.invalidateQueries({ queryKey: BLOCKS_KEY }),
	});
}

export function useRemoveBlock() {
	const client = useQueryClient();
	return useMutation({
		mutationFn: (id: number) => apiDelete(`/openings/play/blocks/${String(id)}`),
		onSuccess: () => client.invalidateQueries({ queryKey: BLOCKS_KEY }),
	});
}

/** The shortest search the server answers. */
const MIN_SEARCH_LENGTH = 2;

/** Opening names that contain every word of `text`. */
export function useOpeningNames(text: string) {
	const search = text.trim();
	return useQuery({
		queryKey: ["opening-names", search],
		queryFn: ({ signal }) =>
			apiGet<string[]>(`/openings/play/opening-names?q=${encodeURIComponent(search)}`, {
				signal,
			}),
		enabled: search.length >= MIN_SEARCH_LENGTH,
		staleTime: CONTENT_STALE_TIME,
	});
}
