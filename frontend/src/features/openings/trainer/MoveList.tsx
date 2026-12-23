import type { MoveOut } from "../api";

interface MoveListProps {
	moves: readonly MoveOut[];
	/** The user's move being judged or awaiting a decision, shown after the others. */
	pending: MoveOut | null;
}

/** Moves in pairs: "1. e4 e5  2. Nf3 ...". The pending move is marked in words, not colour. */
export function MoveList({ moves, pending }: MoveListProps) {
	const all = pending ? [...moves, pending] : [...moves];
	if (all.length === 0) {
		return <p className="muted">No moves yet.</p>;
	}
	const rows: { number: number; white?: string; black?: string }[] = [];
	all.forEach((move, index) => {
		const number = Math.floor(index / 2) + 1;
		const label = pending && index === all.length - 1 ? `${move.san} (?)` : move.san;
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
