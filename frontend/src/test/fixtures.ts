import type {
	CourseDetail,
	JudgeMoveResponse,
	LineDetail,
	MoveOut,
	TrainingProgress,
} from "../features/openings/api";
import type { AttemptOut, ItemProgress, ProgressSummary } from "../features/progress/api";

export const HEALTHY = {
	status: "ok",
	version: "0.1.0",
	database: { ok: true, detail: null },
	content: { ok: true, detail: "1 course, 2 lines" },
	engine: { available: true, name: "Stockfish 17.1" },
};

export const AI = { origin: "ai" } as const;
export const SOURCED = {
	origin: "sourced",
	source_id: "wikibooks-chess-opening-theory",
	source_name: "Wikibooks: Chess Opening Theory",
	url: "https://en.wikibooks.org/w/index.php?title=Chess_Opening_Theory&oldid=1",
	retrieved_at: "2026-12-23",
} as const;

export const COURSE: CourseDetail = {
	id: "italian-test",
	name: "Italian Game (test)",
	side: "white",
	eco_codes: ["C50"],
	main_line_id: "giuoco-piano",
	line_count: 2,
	summary: { text: "A test course.", provenance: AI },
	start_fen: "r1bqkbnr/pppp1ppp/2n5/4p3/2B1P3/5N2/PPPP1PPP/RNBQK2R b KQkq - 3 3",
	lines: [
		{
			id: "giuoco-piano",
			name: "Giuoco Piano",
			kind: "main",
			parent_line_id: null,
			branch_ply: null,
			branch_move: null,
			move_count: 3,
		},
		{
			id: "two-knights",
			name: "Two Knights",
			kind: "side",
			parent_line_id: "giuoco-piano",
			branch_ply: 2,
			branch_move: { uci: "e7e5", san: "e5" },
			move_count: 3,
		},
	],
};

export const MOVES = {
	e4: { uci: "e2e4", san: "e4" },
	e5: { uci: "e7e5", san: "e5" },
	Nf3: { uci: "g1f3", san: "Nf3" },
	d4: { uci: "d2d4", san: "d4" },
	Qh5: { uci: "d1h5", san: "Qh5" },
	Nc6: { uci: "b8c6", san: "Nc6" },
} satisfies Record<string, MoveOut>;

/** A short main line for White: 1.e4 e5 2.Nf3. */
export const LINE: LineDetail = {
	id: "giuoco-piano",
	course_id: "italian-test",
	name: "Giuoco Piano",
	kind: "main",
	parent_line_id: null,
	branch_ply: null,
	branch_move: null,
	move_count: 3,
	side: "white",
	moves: [MOVES.e4, MOVES.e5, MOVES.Nf3],
	notes: [{ ply: 3, text: "Attacks the e5-pawn.", provenance: SOURCED }],
	summary: {
		why_good: { text: "White develops quickly.", provenance: SOURCED },
		main_idea: { text: "Build the centre.", provenance: AI },
		plans: null,
	},
	move_sources: [
		{
			source_id: "lichess-chess-openings",
			source_name: "lichess-org/chess-openings",
			locator: "C40 King's Knight Opening",
			up_to_ply: 3,
			engine_choice: false,
		},
	],
};

export function progress(changes: Partial<TrainingProgress> = {}): TrainingProgress {
	return {
		line_id: "giuoco-piano",
		line_ply: 2,
		line_complete: false,
		opponent_reply: { move: MOVES.e5, note: null },
		candidate_line_ids: ["giuoco-piano"],
		...changes,
	};
}

export function judged(changes: Partial<JudgeMoveResponse> = {}): JudgeMoveResponse {
	return {
		result: "expected",
		counts_as_mistake: false,
		move: MOVES.e4,
		expected_move: null,
		note: null,
		resynced: false,
		side_line: null,
		continue_allowed: true,
		other_opening: null,
		mistake: null,
		engine: null,
		progress: progress(),
		...changes,
	};
}

export const NOW_ISO = "2026-12-23T09:00:00Z";

export function itemProgress(changes: Partial<ItemProgress> = {}): ItemProgress {
	return {
		item_type: "opening_line",
		item_id: "italian-test/giuoco-piano",
		title: "Giuoco Piano",
		group_id: "italian-test",
		group_title: "Italian Game (test)",
		status: "learned",
		learned: true,
		due: "2027-01-05T09:00:00Z",
		attempts: 2,
		last_attempt_at: NOW_ISO,
		last_rating: "good",
		...changes,
	};
}

export function attemptOut(changes: Partial<AttemptOut> = {}): AttemptOut {
	return {
		id: 1,
		item_type: "opening_line",
		item_id: "italian-test/giuoco-piano",
		title: "Giuoco Piano",
		group_id: "italian-test",
		group_title: "Italian Game (test)",
		mode: "practice",
		mistakes: 0,
		hints_used: 0,
		failed: false,
		rating: "good",
		completed_at: NOW_ISO,
		...changes,
	};
}

export function summary(changes: Partial<ProgressSummary> = {}): ProgressSummary {
	return { items: [], due_count: 0, learned_count: 0, recent: [], ...changes };
}

export const SETTINGS = { board_theme: "green", sound: false, animation_speed: "off" } as const;
