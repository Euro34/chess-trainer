import type { MoveOut, OpeningRef, PlayHint, PlayMoveResponse, PlayProgress } from "../api";
import { SHOWN_COST_CP } from "./playText";

/**
 * One game of the random opening player as a pure state machine; usePlay.ts does the requests.
 *
 *   starting ──► opponent ──► your-turn ──► judging ──► feedback ──(take back)──► your-turn
 *                   ▲                          │
 *                   └── accepted, or kept ─────┴──► finished (the questions follow)
 */
export type PlayStatus =
	"starting" | "opponent" | "your-turn" | "judging" | "feedback" | "finished" | "error";

/** The user's move that left the repertoire. */
export interface Departure {
	move: MoveOut;
	ply: number;
	/** What the repertoire plays there. */
	instead: MoveOut[];
	/** What the move cost, in centipawns; null if the engine could not say. */
	loss: number | null;
}

interface MoveCost {
	loss: number | null;
	/** A move the user played although it was judged a mistake (or could not be judged). */
	insisted: boolean;
}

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
	/** Set until a transposition leads back into the repertoire. Told at the end. */
	leftWith: Departure | null;
	/** What the opening on the board is called so far. */
	opening: OpeningRef | null;
	/** What the user's moves cost, by ply, where they were not the best. */
	costs: Record<number, MoveCost>;
	/** The bot's reply, waiting for the short delay before it is played. */
	pendingProgress: PlayProgress | null;
	/** Known from the first answer to the surprise on; told at the end. */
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
	| { type: "judged"; response: PlayMoveResponse; kept: boolean }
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
		leftWith: null,
		opening: null,
		costs: {},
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
	const loss = response.engine?.loss_cp ?? null;
	const costly = loss === null ? kept : loss >= SHOWN_COST_CP;
	let { leftWith } = state;
	if (response.result === "book") {
		leftWith = null;
	} else if (response.in_repertoire) {
		leftWith = { move: response.move, ply, instead: response.expected_moves, loss };
	}
	return {
		...state,
		moves: [...state.moves, response.move],
		pendingMove: null,
		previewMoves: [],
		feedback: null,
		moveShown: false,
		hint: null,
		hintMovesShown: false,
		leftWith,
		costs: costly ? { ...state.costs, [ply]: { loss, insisted: kept } } : state.costs,
		...afterProgress(progress),
	};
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
				next = updatePart(next, response.in_repertoire, (part) => ({
					...part,
					mistakes: part.mistakes + 1,
				}));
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

/**
 * The costs to show beside the moves, by ply. Until the questions are answered only those the
 * user was already told about: the others say something about the evaluation.
 */
export function shownCosts({ costs }: PlayState, answered: boolean): Record<number, number | null> {
	return Object.fromEntries(
		Object.entries(costs)
			.filter(([, { insisted }]) => insisted || answered)
			.map(([ply, { loss }]) => [ply, loss]),
	);
}

/** Every move to draw on the board: accepted moves, the pending one, then any preview. */
export function shownMoves(state: PlayState): MoveOut[] {
	return [
		...state.moves,
		...(state.pendingMove ? [state.pendingMove] : []),
		...state.previewMoves,
	];
}
