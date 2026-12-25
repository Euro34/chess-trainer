import { Chess } from "chess.js";

/**
 * Chess notation inside prose: "4.d3", "5...d6", "...Bc5", "Nf3", "O-O", "the e5-pawn".
 * Finding the move a token means lets the UI show it on the board.
 */

export type RichToken =
	| { kind: "text"; text: string }
	| {
			kind: "move";
			text: string;
			/** The move number, when written ("4.d3"). */
			number: number | undefined;
			/** True for "4...d6" or "...d6"; undefined when the colour is not written. */
			black: boolean | undefined;
			/** SAN without check marks. */
			san: string;
			/** "the e5-pawn", "the d5-square": a square, not a move. */
			square: boolean;
	  };

const SAN =
	"O-O-O|O-O|[KQRBN][a-h]?[1-8]?x?[a-h][1-8]|[a-h]x[a-h][1-8](?:=[QRBN])?|[a-h][1-8](?:=[QRBN])?";
// Not inside a word or a longer number; an optional move number or "..." in front.
const MOVE_PATTERN = new RegExp(
	`(?<![\\w.])(?:(\\d+)(\\.\\.\\.|…|\\.)\\s?|(\\.\\.\\.|…))?(${SAN})([+#])?(?![\\w])`,
	"g",
);
const SQUARE_PATTERN = /[a-h][1-8](?!.*[a-h][1-8])/;

/** Split prose into plain text and chess-notation tokens. */
export function parseNotation(text: string): RichToken[] {
	const tokens: RichToken[] = [];
	let last = 0;
	for (const match of text.matchAll(MOVE_PATTERN)) {
		const start = match.index;
		const whole = match[0];
		if (start > last) {
			tokens.push({ kind: "text", text: text.slice(last, start) });
		}
		const number = match[1] ? Number(match[1]) : undefined;
		const dots = match[2] ?? match[3];
		tokens.push({
			kind: "move",
			text: whole,
			number,
			black: dots ? dots !== "." : undefined,
			san: match[4] ?? "",
			square: text.charAt(start + whole.length) === "-" && number === undefined,
		});
		last = start + whole.length;
	}
	if (last < text.length) {
		tokens.push({ kind: "text", text: text.slice(last) });
	}
	return tokens;
}

/** Split "**important** words" into bold and plain parts. */
export function parseBold(text: string): { bold: boolean; text: string }[] {
	return text
		.split(/(\*\*[^*]+\*\*)/)
		.filter((part) => part !== "")
		.map((part) =>
			part.startsWith("**") && part.endsWith("**")
				? { bold: true, text: part.slice(2, -2) }
				: { bold: false, text: part },
		);
}

/** Moves played from a known ply: `startPly` is the ply of moves[0] (1 = White's first). */
export interface MoveSequence {
	startPly: number;
	moves: readonly { uci: string; san: string }[];
}

/** What to show on the board for a notation token. */
export interface BoardReference {
	from: string | undefined;
	to: string;
	/** A short description, e.g. "White's move 4: d3". */
	label: string;
}

function stripChecks(san: string): string {
	return san.replace(/[+#]$/, "");
}

function moveLabel(ply: number, san: string): string {
	const side = ply % 2 === 1 ? "White" : "Black";
	return `${side}'s move ${String(Math.ceil(ply / 2))}: ${san}`;
}

function fromSequences(
	token: Extract<RichToken, { kind: "move" }>,
	sequences: readonly MoveSequence[],
): BoardReference | undefined {
	const ply = token.number === undefined ? undefined : token.number * 2 - (token.black ? 0 : 1);
	for (const sequence of sequences) {
		for (const [index, move] of sequence.moves.entries()) {
			const movePly = sequence.startPly + index;
			const plyMatches =
				ply === undefined
					? token.black === undefined || token.black === (movePly % 2 === 0)
					: ply === movePly;
			if (plyMatches && stripChecks(move.san) === token.san) {
				return {
					from: move.uci.slice(0, 2),
					to: move.uci.slice(2, 4),
					label: moveLabel(movePly, move.san),
				};
			}
		}
	}
	return undefined;
}

function fromPosition(san: string, fen: string): BoardReference | undefined {
	try {
		const move = new Chess(fen).move(san);
		return { from: move.from, to: move.to, label: move.san };
	} catch {
		return undefined;
	}
}

/**
 * Find what a token refers to: a move of the given sequences (by number, else by name), a
 * legal move in the current position, or at least its target square.
 */
export function resolveNotation(
	token: Extract<RichToken, { kind: "move" }>,
	sequences: readonly MoveSequence[],
	fen: string,
): BoardReference | undefined {
	const square = SQUARE_PATTERN.exec(token.san)?.[0];
	if (token.square && square) {
		return { from: undefined, to: square, label: `The ${square} square` };
	}
	const found = fromSequences(token, sequences) ?? fromPosition(token.san, fen);
	if (found) {
		return found;
	}
	return square
		? { from: undefined, to: square, label: `${token.san} (square ${square})` }
		: undefined;
}

const FEN_TURN_FIELD = 1;
const FEN_MOVE_NUMBER_FIELD = 5;

/** SAN moves played from `fen`, numbered: "10.Nc3 Nf6 11.Bb3" or "9...Bb6 10.Nc3". */
export function numberMoves(sans: readonly string[], fen: string): string {
	const fields = fen.split(" ");
	let number = Number(fields[FEN_MOVE_NUMBER_FIELD] ?? "1");
	let white = fields[FEN_TURN_FIELD] !== "b";
	const parts: string[] = [];
	sans.forEach((san, index) => {
		if (white) {
			parts.push(`${String(number)}.${san}`);
		} else {
			parts.push(index === 0 ? `${String(number)}...${san}` : san);
			number += 1;
		}
		white = !white;
	});
	return parts.join(" ");
}
