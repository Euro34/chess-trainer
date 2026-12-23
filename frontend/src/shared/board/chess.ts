import { Chess, type Move, type Square } from "chess.js";

/**
 * Small chess.js helpers. The frontend uses chess.js only for interaction and display: which
 * moves are legal, the board position and move names. Whether a move is right or wrong is
 * always decided by the backend.
 */

/** A game with these UCI moves played from the start. Throws if a move is illegal. */
export function replayUci(moves: readonly string[]): Chess {
	const game = new Chess();
	for (const uci of moves) {
		game.move(uciToDescriptor(uci));
	}
	return game;
}

function uciToDescriptor(uci: string): { from: string; to: string; promotion?: string } {
	const promotion = uci.slice(4, 5);
	return {
		from: uci.slice(0, 2),
		to: uci.slice(2, 4),
		...(promotion ? { promotion } : {}),
	};
}

/** The legal moves of the piece on `square` (empty if none, or if it is not its turn). */
export function legalMovesFrom(fen: string, square: string): Move[] {
	return new Chess(fen).moves({ square: square as Square, verbose: true });
}

/** The legal move from `from` to `to`, or undefined. Promotions need `promotion`. */
export function findMove(
	fen: string,
	from: string,
	to: string,
	promotion?: string,
): Move | undefined {
	return legalMovesFrom(fen, from).find((move) => move.to === to && move.promotion === promotion);
}

/** True if moving from `from` to `to` is a legal pawn promotion (a piece must be chosen). */
export function needsPromotion(fen: string, from: string, to: string): boolean {
	return legalMovesFrom(fen, from).some((move) => move.to === to && move.isPromotion());
}

/** The SAN of a UCI move in this position, or undefined if it is not legal. */
export function sanOfUci(fen: string, uci: string): string | undefined {
	try {
		return new Chess(fen).move(uciToDescriptor(uci)).san;
	} catch {
		return undefined;
	}
}

/**
 * Read a typed move: SAN ("Nf3", "O-O", "exd5") or UCI ("g1f3"). Returns the move in UCI,
 * or undefined if it is not a legal move in this position.
 */
export function parseTypedMove(fen: string, text: string): string | undefined {
	const typed = text.trim();
	if (!typed) {
		return undefined;
	}
	const game = new Chess(fen);
	for (const candidate of [typed, typed.replace(/0/g, "O")]) {
		try {
			return game.move(candidate).lan;
		} catch {
			// Not SAN in this spelling; try the next one, then UCI.
		}
	}
	if (/^[a-h][1-8][a-h][1-8][qrbn]?$/i.test(typed)) {
		try {
			return game.move(uciToDescriptor(typed.toLowerCase())).lan;
		} catch {
			return undefined;
		}
	}
	return undefined;
}

/** The origin and target squares of a UCI move, for arrows and highlights. */
export function squaresOf(uci: string): { from: string; to: string } {
	return { from: uci.slice(0, 2), to: uci.slice(2, 4) };
}
