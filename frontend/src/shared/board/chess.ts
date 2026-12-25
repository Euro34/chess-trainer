import { Chess, type Color, type Move, type PieceSymbol, type Square } from "chess.js";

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

/** The colour of the piece on a square, or undefined if it is empty. */
export function pieceColor(fen: string, square: string): Color | undefined {
	return new Chess(fen).get(square as Square)?.color;
}

/** Whose turn it is. */
export function sideToMove(fen: string): "white" | "black" {
	return new Chess(fen).turn() === "w" ? "white" : "black";
}

/** The square of the king that is in check, if there is one. */
export function checkedKing(fen: string): string | undefined {
	const game = new Chess(fen);
	if (!game.inCheck()) {
		return undefined;
	}
	const king = game
		.board()
		.flat()
		.find((piece) => piece?.type === "k" && piece.color === game.turn());
	return king?.square;
}

const FILES = "abcdefgh";
const PAWN_START_RANK: Record<Color, number> = { w: 2, b: 7 };
const KING_HOME: Record<Color, string> = { w: "e1", b: "e8" };
const CASTLING_STEP = 2;

/** Whether a piece could go that far on an empty board (`up` counts towards the opponent). */
function reaches(type: PieceSymbol, right: number, up: number): boolean {
	const [wide, high] = [Math.abs(right), Math.abs(up)];
	switch (type) {
		case "p":
			return up === 1 && wide <= 1;
		case "n":
			return wide * high === 2;
		case "b":
			return wide === high;
		case "r":
			return wide === 0 || high === 0;
		case "q":
			return wide === high || wide === 0 || high === 0;
		case "k":
			return wide <= 1 && high <= 1;
	}
}

/**
 * Where a piece may be premoved to: every square it could reach if nothing stood in the way,
 * because the opponent's move can still open a line or offer a capture.
 */
export function premoveTargets(fen: string, square: string): string[] {
	const piece = new Chess(fen).get(square as Square);
	if (!piece) {
		return [];
	}
	const file = FILES.indexOf(square.charAt(0));
	const rank = Number(square.charAt(1));
	const targets: string[] = [];
	for (let targetFile = 0; targetFile < FILES.length; targetFile += 1) {
		for (let targetRank = 1; targetRank <= FILES.length; targetRank += 1) {
			const right = targetFile - file;
			const up = (targetRank - rank) * (piece.color === "w" ? 1 : -1);
			const doubleStep =
				piece.type === "p" &&
				rank === PAWN_START_RANK[piece.color] &&
				right === 0 &&
				up === 2;
			const castling =
				piece.type === "k" &&
				square === KING_HOME[piece.color] &&
				Math.abs(right) === CASTLING_STEP &&
				up === 0;
			const moved = right !== 0 || up !== 0;
			if (moved && (reaches(piece.type, right, up) || doubleStep || castling)) {
				targets.push(`${FILES.charAt(targetFile)}${String(targetRank)}`);
			}
		}
	}
	return targets;
}

/** The position with one piece put elsewhere, legal or not: how a premove is drawn. */
export function withPieceMoved(fen: string, from: string, to: string): string {
	const game = new Chess(fen);
	const piece = game.remove(from as Square);
	if (piece) {
		game.put(piece, to as Square);
	}
	return game.fen();
}

const POSITION_KEY_FIELDS = 4;

/** What identifies the position after these moves for the server: a FEN without the counters. */
export function positionKey(uciMoves: readonly string[]): string {
	return replayUci(uciMoves).fen().split(" ").slice(0, POSITION_KEY_FIELDS).join(" ");
}
