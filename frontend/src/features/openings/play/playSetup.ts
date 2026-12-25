import type { BoardSide } from "../../../shared/board/ChessBoard";
import type { SurpriseFrequency } from "../api";

export type SideChoice = BoardSide | "random";

/** What the user chooses before a game. It travels in the URL, so a reload keeps it. */
export interface PlaySetup {
	side: SideChoice;
	surprise: SurpriseFrequency;
}

/** What identifies a game: the server repeats all its random choices from the seed. */
export interface Game {
	side: BoardSide;
	seed: number;
	surprise: SurpriseFrequency;
}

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
	{ value: "never", label: "Never", description: "The opponent only plays your courses." },
	{
		value: "sometimes",
		label: "Sometimes",
		description: "In about 1 game in 4 the opponent plays a move outside your courses.",
	},
	{
		value: "often",
		label: "Often",
		description: "In about every second game the opponent plays a move outside your courses.",
	},
	{
		value: "always",
		label: "Always",
		description:
			"The opponent leaves your courses once in every game, if the line is long enough.",
	},
];

export const DEFAULT_SETUP: PlaySetup = { side: "white", surprise: "sometimes" };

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
	return {
		side: known(SIDE_CHOICES, params.get("side"), DEFAULT_SETUP.side),
		surprise: known(SURPRISE_CHOICES, params.get("surprise"), DEFAULT_SETUP.surprise),
	};
}

export function playUrl({ side, surprise }: PlaySetup): string {
	return `/openings/play?${new URLSearchParams({ side, surprise }).toString()}`;
}

export function newGame({ side, surprise }: PlaySetup): Game {
	return {
		side: side === "random" ? (Math.random() < 0.5 ? "white" : "black") : side,
		seed: Math.floor(Math.random() * SEED_LIMIT),
		surprise,
	};
}
