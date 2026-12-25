import type { JudgeMoveResponse, MoveOut, NoteOut, TrainingProgress } from "../api";

/**
 * The trainer as a pure state machine. Components dispatch actions; the hook in useTrainer.ts
 * performs the API calls and the opponent's delay. Keeping the rules here makes them testable
 * without a browser.
 *
 *   starting ──► opponent ──► your-turn ──► judging ──► feedback ──(take back)──► your-turn
 *                   ▲              │                        │
 *                   └──────────────┴── expected / continue ─┘──► complete
 */

export type TrainerStatus =
	"starting" | "opponent" | "your-turn" | "judging" | "feedback" | "complete" | "error";

/** How much help was asked for in this attempt: a hint, then showing the move. */
export type HintLevel = 0 | 1 | 2;

export interface TrainerState {
	/** Counts restarts, so a finished attempt is recorded exactly once. */
	attempt: number;
	lineId: string;
	/** Lines that still fit the moves played, best first (mixed practice narrows these). */
	candidates: string[];
	status: TrainerStatus;
	/** Accepted moves on the board, both sides, from the start position. */
	moves: MoveOut[];
	/** Moves of the line played so far, as the server counts them (see TrainingProgress). */
	linePly: number;
	/** The user's move while it is judged or while its feedback is shown. */
	pendingMove: MoveOut | null;
	/** A refutation or engine reply shown on the board after a wrong move (display only). */
	previewMoves: MoveOut[];
	feedback: JudgeMoveResponse | null;
	/** The opponent's reply, waiting for the short delay before it is played. */
	pendingProgress: TrainingProgress | null;
	notes: NoteOut[];
	mistakes: number;
	hintLevel: HintLevel;
	/** Hints used in this attempt (any position). */
	hintsUsed: number;
	/** The user gave up and asked to see the move: the attempt counts as failed. */
	failed: boolean;
	error: string | null;
}

export type TrainerAction =
	| { type: "restart"; lineId: string; opponentStarts: boolean }
	| { type: "opponent-move-ready"; progress: TrainingProgress }
	| { type: "opponent-moved" }
	| { type: "submit"; move: MoveOut }
	| { type: "judged"; response: JudgeMoveResponse }
	| { type: "take-back" }
	| { type: "continue-there" }
	| { type: "show-preview" }
	| { type: "hint" }
	| { type: "analysed" }
	| { type: "failed"; message: string };

export function initialTrainerState(
	lineId: string,
	opponentStarts: boolean,
	attempt = 0,
): TrainerState {
	return {
		attempt,
		lineId,
		candidates: [],
		status: opponentStarts ? "starting" : "your-turn",
		moves: [],
		linePly: 0,
		pendingMove: null,
		previewMoves: [],
		feedback: null,
		pendingProgress: null,
		notes: [],
		mistakes: 0,
		hintLevel: 0,
		hintsUsed: 0,
		failed: false,
		error: null,
	};
}

/** Apply a server answer that lets training go on: the move stands, maybe a reply follows. */
function advance(state: TrainerState, move: MoveOut, progress: TrainingProgress): TrainerState {
	return {
		...state,
		moves: [...state.moves, move],
		pendingMove: null,
		previewMoves: [],
		feedback: null,
		hintLevel: 0,
		...afterProgress(progress),
	};
}

function afterProgress(progress: TrainingProgress): Partial<TrainerState> {
	// In mixed practice the server may switch to another line at any answer.
	const line = { lineId: progress.line_id, candidates: progress.candidate_line_ids };
	if (progress.opponent_reply) {
		return { ...line, status: "opponent", pendingProgress: progress };
	}
	return {
		...line,
		status: progress.line_complete ? "complete" : "your-turn",
		linePly: progress.line_ply,
		pendingProgress: null,
	};
}

export function trainerReducer(state: TrainerState, action: TrainerAction): TrainerState {
	switch (action.type) {
		case "restart":
			return initialTrainerState(action.lineId, action.opponentStarts, state.attempt + 1);

		case "opponent-move-ready":
			return { ...state, ...afterProgress(action.progress) };

		case "opponent-moved": {
			const progress = state.pendingProgress;
			const reply = progress?.opponent_reply;
			if (!progress || !reply) {
				return state;
			}
			return {
				...state,
				moves: [...state.moves, reply.move],
				linePly: progress.line_ply,
				notes: reply.note ? [...state.notes, reply.note] : state.notes,
				pendingProgress: null,
				status: progress.line_complete ? "complete" : "your-turn",
			};
		}

		case "submit":
			if (state.status !== "your-turn") {
				return state;
			}
			return { ...state, status: "judging", pendingMove: action.move, error: null };

		case "judged": {
			const { response } = action;
			const move = state.pendingMove ?? response.move;
			const mistakes = state.mistakes + (response.counts_as_mistake ? 1 : 0);
			if (response.result === "expected" && response.progress) {
				const notes = response.note ? [...state.notes, response.note] : state.notes;
				return advance({ ...state, mistakes, notes }, move, response.progress);
			}
			return { ...state, mistakes, status: "feedback", feedback: response };
		}

		case "take-back":
			if (state.status !== "feedback" && state.status !== "error") {
				return state;
			}
			return {
				...state,
				status: "your-turn",
				pendingMove: null,
				previewMoves: [],
				feedback: null,
				error: null,
			};

		case "continue-there": {
			const progress = state.feedback?.progress;
			if (state.feedback?.result !== "side_line" || !progress || !state.pendingMove) {
				return state;
			}
			return advance(state, state.pendingMove, progress);
		}

		case "show-preview": {
			const feedback = state.feedback;
			const refutation = feedback?.mistake?.refutation;
			const reply = feedback?.engine?.reply;
			const preview = refutation && refutation.length > 0 ? refutation : reply ? [reply] : [];
			return { ...state, previewMoves: preview };
		}

		case "hint": {
			if (state.status !== "your-turn" || state.hintLevel >= 2) {
				return state;
			}
			const hintLevel: HintLevel = state.hintLevel === 0 ? 1 : 2;
			return {
				...state,
				hintLevel,
				hintsUsed: state.hintsUsed + (hintLevel === 1 ? 1 : 0),
				failed: state.failed || hintLevel === 2,
			};
		}

		case "analysed":
			// The analysis shows the move, like the second hint.
			return state.status === "complete" ? state : { ...state, failed: true };

		case "failed":
			return { ...state, status: "error", error: action.message };
	}
}

/** Every move to draw on the board: accepted moves, the pending one, then any preview. */
export function boardMoves(state: TrainerState): string[] {
	const moves = state.moves.map((move) => move.uci);
	if (state.pendingMove) {
		moves.push(state.pendingMove.uci);
	}
	return [...moves, ...state.previewMoves.map((move) => move.uci)];
}
