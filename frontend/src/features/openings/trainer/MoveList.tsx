import type { ReactNode } from "react";

import type { MoveOut } from "../api";

interface MoveListProps {
	moves: readonly MoveOut[];
	/** The user's move being judged or awaiting a decision, shown after the others. */
	pending: MoveOut | null;
	/** When set, each move is a button that jumps to the position after it (ply from 1). */
	onSelect?: (ply: number) => void;
	/** The ply shown on the board, marked with aria-current. */
	currentPly?: number;
}

/** Moves in pairs: "1. e4 e5  2. Nf3 ...". The pending move is marked in words, not colour. */
export function MoveList({ moves, pending, onSelect, currentPly }: MoveListProps) {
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
		const label = cell(
			index,
			pending && index === all.length - 1 ? `${move.san} (?)` : move.san,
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
