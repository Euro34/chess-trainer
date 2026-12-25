import type { BoardSide } from "../../../shared/board/ChessBoard";
import type { BlockedReplies, BlockOut, PlayMode, SurpriseFrequency } from "../api";

export type SideChoice = BoardSide | "random";

/** What the user chooses before a game. It travels in the URL, so a reload keeps it. */
export interface PlaySetup {
	mode: PlayMode;
	side: SideChoice;
	surprise: SurpriseFrequency;
	/** Where a rating begins; only used for the first rated game of a side. */
	startRating: number;
}

/** What identifies a game: the server repeats all its random choices from the seed. */
export interface Game {
	side: BoardSide;
	mode: PlayMode;
	seed: number;
	surprise: SurpriseFrequency;
	/** The user's list when the game began. Changes count from the next game on. */
	blocked: BlockedReplies;
}

export const MODE_CHOICES: readonly { value: PlayMode; label: string; description: string }[] = [
	{
		value: "training",
		label: "Training",
		description: "The game stops at mistakes. Take moves back and ask for hints. No rating.",
	},
	{
		value: "rated",
		label: "Rated",
		description: "Nothing stops you and nobody helps. The review and your rating come after.",
	},
];

export const START_RATINGS = [800, 1200, 1600, 2000] as const;

export const SIDE_CHOICES: readonly { value: SideChoice; label: string }[] = [
	{ value: "white", label: "White" },
	{ value: "black", label: "Black" },
	{ value: "random", label: "Random" },
];

export const SURPRISE_CHOICES: readonly {
	value: SurpriseFrequency;
	label: string;
	description: string;
}[] = [
	{ value: "never", label: "Never", description: "The opponent only plays known openings." },
	{
		value: "sometimes",
		label: "Sometimes",
		description: "In about 1 game in 4 the opponent sets a trap, or blunders.",
	},
	{
		value: "often",
		label: "Often",
		description: "In about every second game the opponent sets a trap, or blunders.",
	},
	{
		value: "always",
		label: "Always",
		description: "The opponent tries a trap or a blunder in every game.",
	},
];

export const DEFAULT_SETUP: PlaySetup = {
	mode: "training",
	side: "white",
	surprise: "sometimes",
	startRating: 1200,
};

/** Seeds are below this limit (the API's MAX_SEED + 1). */
const SEED_LIMIT = 2 ** 31;

function known<T extends string>(
	choices: readonly { value: T }[],
	value: string | null,
	fallback: T,
): T {
	return choices.find((choice) => choice.value === value)?.value ?? fallback;
}

/** The setup in a URL; anything missing or unknown gets the default. */
export function parseSetup(params: URLSearchParams): PlaySetup {
	const start = Number(params.get("start"));
	return {
		mode: known(MODE_CHOICES, params.get("mode"), DEFAULT_SETUP.mode),
		side: known(SIDE_CHOICES, params.get("side"), DEFAULT_SETUP.side),
		surprise: known(SURPRISE_CHOICES, params.get("surprise"), DEFAULT_SETUP.surprise),
		startRating: START_RATINGS.find((rating) => rating === start) ?? DEFAULT_SETUP.startRating,
	};
}

export function playUrl({ mode, side, surprise, startRating }: PlaySetup): string {
	const params = new URLSearchParams({ mode, side, surprise });
	if (mode === "rated") {
		params.set("start", String(startRating));
	}
	return `/openings/play?${params.toString()}`;
}

/** The part of the user's list that matters when playing `side`, as the API wants it. */
export function blockedFor(side: BoardSide, blocks: readonly BlockOut[]): BlockedReplies {
	const own = blocks.filter((block) => block.side === side);
	return {
		moves: own.flatMap(({ position_key, move }) =>
			position_key !== null && move ? [{ position_key, uci: move.uci }] : [],
		),
		openings: own.flatMap(({ opening }) => (opening === null ? [] : [opening])),
	};
}

export function newGame(
	{ mode, side: choice, surprise }: PlaySetup,
	blocks: readonly BlockOut[],
): Game {
	const side = choice === "random" ? (Math.random() < 0.5 ? "white" : "black") : choice;
	return {
		side,
		mode,
		seed: Math.floor(Math.random() * SEED_LIMIT),
		surprise,
		blocked: blockedFor(side, blocks),
	};
}
