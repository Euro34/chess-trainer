import { useCallback, useEffect, useRef } from "react";

import {
	type AttemptIn,
	type AttemptResult,
	OPENING_LINE,
	openingLineId,
	useRecordAttempt,
} from "../../progress/api";
import type { TrainerState } from "./trainerState";

export interface AttemptRecording {
	status: "idle" | "saving" | "saved" | "error";
	result: AttemptResult | undefined;
	retry: () => void;
}

/** The parts of a training state that are recorded, once its status is "complete". */
type FinishedAttempt = Pick<
	TrainerState,
	"attempt" | "lineId" | "status" | "mistakes" | "hintsUsed" | "failed"
>;

/**
 * Stores each finished attempt once. The line credited is the one actually finished, which
 * after "Continue there" or in mixed practice may differ from the line the attempt began on.
 */
export function useAttemptRecording(
	courseId: string,
	mode: AttemptIn["mode"],
	state: FinishedAttempt,
): AttemptRecording {
	const record = useRecordAttempt();
	const { mutate, reset } = record;
	const recordedAttempt = useRef<number | null>(null);
	const complete = state.status === "complete";

	const save = useCallback(() => {
		mutate({
			item_type: OPENING_LINE,
			item_id: openingLineId(courseId, state.lineId),
			mode,
			mistakes: state.mistakes,
			hints_used: state.hintsUsed,
			failed: state.failed,
		});
	}, [mutate, courseId, mode, state.lineId, state.mistakes, state.hintsUsed, state.failed]);

	useEffect(() => {
		if (!complete) {
			// A new attempt: forget the previous answer.
			if (recordedAttempt.current !== null && recordedAttempt.current !== state.attempt) {
				reset();
			}
			return;
		}
		if (recordedAttempt.current === state.attempt) {
			return;
		}
		recordedAttempt.current = state.attempt;
		save();
	}, [complete, state.attempt, save, reset]);

	const status = record.isPending
		? "saving"
		: record.isError
			? "error"
			: record.isSuccess
				? "saved"
				: "idle";
	return { status, result: record.data, retry: save };
}
