import type { ReactNode } from "react";

import type { MoveOut } from "../api";

/** A verdict shown beside a move: the symbol to look at, the word to hear. */
export interface MoveMark {
	symbol: string;
	label: string;
	tone: "good" | "neutral" | "warn" | "bad";
}

interface MoveListProps {
	moves: readonly MoveOut[];
	/** The user's move being judged or awaiting a decision, shown after the others. */
	pending: MoveOut | null;
	/** When set, each move is a button that jumps to the position after it (ply from 1). */
	onSelect?: (ply: number) => void;
	/** The ply shown on the board, marked with aria-current. */
	currentPly?: number;
	/** The verdict on a move, by ply. */
	marks?: Readonly<Record<number, MoveMark>>;
	/** What a move cost against the best one, in centipawns (null: not known), by ply. */
	costs?: Readonly<Record<number, number | null>>;
}

const CENTIPAWNS_PER_PAWN = 100;

/** Says beside a move that it was not the best one, and by how much if that is known. */
function MoveCost({ cost }: { cost: number | null }) {
	const pawns = cost === null ? null : (cost / CENTIPAWNS_PER_PAWN).toFixed(1);
	return (
		<small className="move-list__cost">
			<span aria-hidden="true">{pawns === null ? "not best" : `−${pawns}`}</span>
			<span className="visually-hidden">
				{pawns === null ? "not the best move" : `${pawns} pawns worse than the best move`}
			</span>
		</small>
	);
}

/** Moves in pairs: "1. e4 e5  2. Nf3 ...". The pending move is marked in words, not colour. */
export function MoveList({ moves, pending, onSelect, currentPly, marks, costs }: MoveListProps) {
	const all = pending ? [...moves, pending] : [...moves];
	if (all.length === 0) {
		return <p className="muted">No moves yet.</p>;
	}
	const cell = (index: number, label: string) => {
		if (!onSelect) {
			return label;
		}
		const ply = index + 1;
		return (
			<button
				type="button"
				className="move-list__move"
				aria-current={ply === currentPly ? "step" : undefined}
				onClick={() => {
					onSelect(ply);
				}}
			>
				{label}
			</button>
		);
	};
	const rows: { number: number; white?: ReactNode; black?: ReactNode }[] = [];
	all.forEach((move, index) => {
		const number = Math.floor(index / 2) + 1;
		const cost = costs?.[index + 1];
		const text = cell(
			index,
			pending && index === all.length - 1 ? `${move.san} (?)` : move.san,
		);
		const mark = marks?.[index + 1];
		const label = (
			<>
				{text}
				{mark && (
					<span className={`move-mark move-mark--${mark.tone}`}>
						<span aria-hidden="true">{mark.symbol}</span>
						<span className="visually-hidden">{mark.label}</span>
					</span>
				)}
				{cost !== undefined && <MoveCost cost={cost} />}
			</>
		);
		if (index % 2 === 0) {
			rows.push({ number, white: label });
		} else {
			const row = rows[rows.length - 1];
			if (row) {
				row.black = label;
			}
		}
	});
	return (
		<ol className="move-list" aria-label="Moves played">
			{rows.map((row) => (
				<li key={row.number} className="move-list__row">
					<span className="move-list__number">{row.number}.</span>
					<span>{row.white}</span>
					<span>{row.black ?? ""}</span>
				</li>
			))}
		</ol>
	);
}
