import type { MoveOut, PlayMoveResponse, PlayProgress } from "../api";

/**
 * One game of the random opening player as a pure state machine; usePlay.ts does the requests.
 *
 *   starting ──► opponent ──► your-turn ──► judging ──► feedback ──(take back)──► your-turn
 *                   ▲                          │
 *                   └──────── accepted ────────┴──► finished (the questions follow)
 */
export type PlayStatus =
	"starting" | "opponent" | "your-turn" | "judging" | "feedback" | "finished" | "error";

/** How one part of the game went: the repertoire, or the answers to the surprise. */
export interface PartResult {
	mistakes: number;
	/** The user asked to see the move. */
	failed: boolean;
}

export interface PlayState {
	status: PlayStatus;
	/** Accepted moves on the board, both sides. */
	moves: MoveOut[];
	/** The user's move while it is judged or its feedback is shown. */
	pendingMove: MoveOut | null;
	/** A refutation or engine reply shown on the board (display only). */
	previewMoves: MoveOut[];
	feedback: PlayMoveResponse | null;
	/** The accepted moves were shown for this feedback. */
	moveShown: boolean;
	/** The bot's reply, waiting for the short delay before it is played. */
	pendingProgress: PlayProgress | null;
	/** Set from the first answer to the surprise on, never earlier. */
	surprise: PlayMoveResponse["surprise"];
	memory: PartResult;
	response: PartResult;
	/** How the game ended: the line reached and its questions. */
	ending: PlayProgress | null;
	error: string | null;
}

export type PlayAction =
	| { type: "opponent-move-ready"; progress: PlayProgress }
	| { type: "opponent-moved" }
	| { type: "submit"; move: MoveOut }
	| { type: "judged"; response: PlayMoveResponse }
	| { type: "take-back" }
	| { type: "show-move" }
	| { type: "show-preview" }
	| { type: "failed"; message: string };

const CLEAN: PartResult = { mistakes: 0, failed: false };

export function initialPlayState(userStarts: boolean): PlayState {
	return {
		status: userStarts ? "your-turn" : "starting",
		moves: [],
		pendingMove: null,
		previewMoves: [],
		feedback: null,
		moveShown: false,
		pendingProgress: null,
		surprise: null,
		memory: CLEAN,
		response: CLEAN,
		ending: null,
		error: null,
	};
}

function afterProgress(progress: PlayProgress): Partial<PlayState> {
	if (progress.opponent_reply) {
		return { status: "opponent", pendingProgress: progress };
	}
	return progress.finished
		? { status: "finished", ending: progress, pendingProgress: null }
		: { status: "your-turn", pendingProgress: null };
}

/** Change the result of the part being played: before the surprise is told, or after. */
function updatePart(state: PlayState, change: (part: PartResult) => PartResult): PlayState {
	return state.surprise
		? { ...state, response: change(state.response) }
		: { ...state, memory: change(state.memory) };
}

export function playReducer(state: PlayState, action: PlayAction): PlayState {
	switch (action.type) {
		case "opponent-move-ready":
			return { ...state, ...afterProgress(action.progress) };

		case "opponent-moved": {
			const progress = state.pendingProgress;
			if (!progress?.opponent_reply) {
				return state;
			}
			return {
				...state,
				moves: [...state.moves, progress.opponent_reply],
				...afterProgress({ ...progress, opponent_reply: null }),
			};
		}

		case "submit":
			if (state.status !== "your-turn") {
				return state;
			}
			return { ...state, status: "judging", pendingMove: action.move, error: null };

		case "judged": {
			const { response } = action;
			let next: PlayState = { ...state, surprise: response.surprise ?? state.surprise };
			if (response.counts_as_mistake) {
				next = updatePart(next, (part) => ({ ...part, mistakes: part.mistakes + 1 }));
			}
			if (!response.progress) {
				return { ...next, status: "feedback", feedback: response, moveShown: false };
			}
			return {
				...next,
				moves: [...state.moves, response.move],
				pendingMove: null,
				feedback: null,
				...afterProgress(response.progress),
			};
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
				moveShown: false,
				error: null,
			};

		case "show-move":
			if (!state.feedback) {
				return state;
			}
			return updatePart({ ...state, moveShown: true }, (part) => ({
				...part,
				failed: true,
			}));

		case "show-preview": {
			const refutation = state.feedback?.mistake?.refutation ?? [];
			const reply = state.feedback?.engine?.reply;
			return {
				...state,
				previewMoves: refutation.length > 0 ? refutation : reply ? [reply] : [],
			};
		}

		case "failed":
			return { ...state, status: "error", error: action.message };
	}
}

/** Every move to draw on the board: accepted moves, the pending one, then any preview. */
export function shownMoves(state: PlayState): MoveOut[] {
	return [
		...state.moves,
		...(state.pendingMove ? [state.pendingMove] : []),
		...state.previewMoves,
	];
}
