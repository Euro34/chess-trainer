import type { ReactNode } from "react";

import { childrenOf, type MoveNode, type MoveTree, START } from "./moveTree";

interface VariationListProps {
	tree: MoveTree;
	onSelect: (id: number) => void;
}

/** "3. " or "3... ". */
function moveNumber(ply: number): string {
	return `${String(Math.ceil(ply / 2))}${ply % 2 === 1 ? "." : "..."}`;
}

/** The moves in one paragraph, with variations in brackets after the move they replace. */
export function VariationList({ tree, onSelect }: VariationListProps) {
	if (tree.first.length === 0) {
		return <p className="muted">No moves yet. Move the pieces of either side.</p>;
	}
	return (
		<div className="variations" role="group" aria-label="Moves and variations">
			<Moves tree={tree} after={START} onSelect={onSelect} />
		</div>
	);
}

interface MovesProps extends VariationListProps {
	/** The node whose continuations are listed. */
	after: number;
}

/** The main continuation after a node, and at each step the variations. */
function Moves({ tree, after, onSelect }: MovesProps) {
	const parts: ReactNode[] = [];
	// Black's moves need a number where nothing of White stands right before them.
	let interrupted = true;
	let children = childrenOf(tree, after);
	while (children.length > 0) {
		const [main, ...others] = children;
		const node = tree.nodes[main ?? START];
		if (!node) {
			break;
		}
		parts.push(
			<Move
				key={node.id}
				node={node}
				numbered={interrupted}
				current={node.id === tree.current}
				onSelect={onSelect}
			/>,
		);
		for (const id of others) {
			const other = tree.nodes[id];
			if (other) {
				parts.push(
					<span key={id} className="variations__side">
						(
						<Move
							node={other}
							numbered
							current={id === tree.current}
							onSelect={onSelect}
						/>
						<Moves tree={tree} after={id} onSelect={onSelect} />)
					</span>,
				);
			}
		}
		interrupted = others.length > 0;
		children = node.children;
	}
	return parts;
}

interface MoveProps {
	node: MoveNode;
	numbered: boolean;
	current: boolean;
	onSelect: (id: number) => void;
}

function Move({ node, numbered, current, onSelect }: MoveProps) {
	const { id, ply, move } = node;
	return (
		<button
			type="button"
			className="move-button"
			aria-current={current ? "step" : undefined}
			onClick={() => {
				onSelect(id);
			}}
		>
			{(numbered || ply % 2 === 1) && (
				<span className="variations__number">{moveNumber(ply)} </span>
			)}
			{move.san}
		</button>
	);
}
