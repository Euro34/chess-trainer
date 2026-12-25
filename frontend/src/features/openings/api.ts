import { useQuery } from "@tanstack/react-query";

import { apiGet, apiPost } from "../../shared/api/client";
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
export type KeyFactor = PlayQuiz["factors"][number];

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
