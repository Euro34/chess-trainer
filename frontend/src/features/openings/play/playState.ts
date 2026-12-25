import type {
	BlockedReplies,
	MoveOut,
	OpeningRef,
	PlayHint,
	PlayMoveResponse,
	PlayProgress,
} from "../api";

/**
 * One game of the random opening player as a pure state machine; usePlay.ts does the requests.
 * In a rated game every move is accepted, so there is no feedback.
 *
 *   starting ──► opponent ──► your-turn ──► judging ──► feedback ──(take back)──► your-turn
 *                   ▲                          │
 *                   └── accepted, or kept ─────┴──► finished (the questions follow)
 */
export type PlayStatus =
	"starting" | "opponent" | "your-turn" | "judging" | "feedback" | "finished" | "error";

/** How one part of the game went: in the repertoire, or outside it. */
export interface PartResult {
	mistakes: number;
	hints: number;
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
	/** Help asked for in this position: first the pieces, then the moves. */
	hint: PlayHint | null;
	hintMovesShown: boolean;
	/** What the opening on the board is called so far. */
	opening: OpeningRef | null;
	/**
	 * Moves the user played although they were judged mistakes (or could not be judged): what
	 * they cost, by ply. What other moves cost would say something about the evaluation.
	 */
	costs: Record<number, number | null>;
	/** Where the game stopped at a mistake, by ply, whether or not it was taken back. */
	stops: number[];
	/** The bot's reply, waiting for the short delay before it is played. */
	pendingProgress: PlayProgress | null;
	memory: PartResult;
	response: PartResult;
	/**
	 * The list the bot last decided with. It explains how the game ended, so a finished game is
	 * sent with it, whatever has been blocked or allowed since.
	 */
	blocked: BlockedReplies;
	/** How the game ended: the line reached and its questions. */
	ending: PlayProgress | null;
	error: string | null;
}

export type PlayAction =
	| { type: "opponent-move-ready"; progress: PlayProgress; blocked: BlockedReplies }
	| { type: "opponent-moved" }
	| { type: "submit"; move: MoveOut }
	| { type: "judged"; response: PlayMoveResponse; kept: boolean; blocked: BlockedReplies }
	| { type: "keep" }
	| { type: "hinted"; hint: PlayHint; ply: number }
	| { type: "show-hint-moves" }
	| { type: "take-back" }
	| { type: "show-move" }
	| { type: "show-preview" }
	| { type: "failed"; message: string };

const CLEAN: PartResult = { mistakes: 0, hints: 0, failed: false };

export function initialPlayState(userStarts: boolean): PlayState {
	return {
		status: userStarts ? "your-turn" : "starting",
		moves: [],
		pendingMove: null,
		previewMoves: [],
		feedback: null,
		moveShown: false,
		hint: null,
		hintMovesShown: false,
		opening: null,
		costs: {},
		stops: [],
		pendingProgress: null,
		memory: CLEAN,
		response: CLEAN,
		blocked: { moves: [], openings: [] },
		ending: null,
		error: null,
	};
}

function afterProgress(progress: PlayProgress): Partial<PlayState> {
	if (progress.opponent_reply) {
		return { status: "opponent", pendingProgress: progress };
	}
	return {
		pendingProgress: null,
		opening: progress.opening,
		...(progress.finished ? { status: "finished", ending: progress } : { status: "your-turn" }),
	};
}

/** Change the result of the part the position belongs to. */
function updatePart(
	state: PlayState,
	inRepertoire: boolean,
	change: (part: PartResult) => PartResult,
): PlayState {
	return inRepertoire
		? { ...state, memory: change(state.memory) }
		: { ...state, response: change(state.response) };
}

/** The state after a move that stands: where the game is now and what the move cost. */
function acceptMove(
	state: PlayState,
	response: PlayMoveResponse,
	progress: PlayProgress,
	kept: boolean,
): PlayState {
	const ply = state.moves.length + 1;
	return {
		...state,
		moves: [...state.moves, response.move],
		pendingMove: null,
		previewMoves: [],
		feedback: null,
		moveShown: false,
		hint: null,
		hintMovesShown: false,
		costs: kept ? { ...state.costs, [ply]: response.engine?.loss_cp ?? null } : state.costs,
		...afterProgress(progress),
	};
}

export function playReducer(state: PlayState, action: PlayAction): PlayState {
	switch (action.type) {
		case "opponent-move-ready":
			return { ...state, blocked: action.blocked, ...afterProgress(action.progress) };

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
			const { response, blocked } = action;
			let next: PlayState = { ...state, blocked };
			if (response.counts_as_mistake) {
				next = updatePart(
					{ ...next, stops: [...state.stops, state.moves.length + 1] },
					response.in_repertoire,
					(part) => ({ ...part, mistakes: part.mistakes + 1 }),
				);
			}
			if (!response.progress) {
				return { ...next, status: "feedback", feedback: response, moveShown: false };
			}
			return acceptMove(next, response, response.progress, action.kept);
		}

		case "keep":
			if (state.status !== "feedback") {
				return state;
			}
			return { ...state, status: "judging", previewMoves: [] };

		case "hinted": {
			const { hint, ply } = action;
			// The answer may arrive after the user has already moved.
			if (state.status !== "your-turn" || state.moves.length !== ply) {
				return state;
			}
			const next: PlayState = { ...state, hint, hintMovesShown: false };
			return hint.moves.length === 0
				? next
				: updatePart(next, hint.in_repertoire, (part) => ({
						...part,
						hints: part.hints + 1,
					}));
		}

		case "show-hint-moves":
			if (!state.hint) {
				return state;
			}
			return updatePart(
				{ ...state, hintMovesShown: true },
				state.hint.in_repertoire,
				(part) => ({ ...part, failed: true }),
			);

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
			return updatePart(
				{ ...state, moveShown: true },
				state.feedback.in_repertoire,
				(part) => ({ ...part, failed: true }),
			);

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
