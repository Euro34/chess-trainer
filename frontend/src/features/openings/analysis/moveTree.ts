import type { MoveOut } from "../api";

/**
 * Moves with variations. The first child of a node is its main continuation, the others are
 * variations in the order they were tried. All functions return a new tree.
 */
export interface MoveNode {
	id: number;
	/** The move that led here, 1 for White's first one. */
	ply: number;
	move: MoveOut;
	parent: number;
	children: readonly number[];
}

export interface MoveTree {
	nodes: Readonly<Record<number, MoveNode>>;
	/** What follows the start position. */
	first: readonly number[];
	/** The position on the board (START for the start position). */
	current: number;
	/** The end of the line that is being stepped through; `current` is on it. */
	tip: number;
	nextId: number;
}

/** Stands for the start position, which has no move. */
export const START = 0;

const EMPTY: MoveTree = { nodes: {}, first: [], current: START, tip: START, nextId: 1 };

export function childrenOf(tree: MoveTree, id: number): readonly number[] {
	return id === START ? tree.first : (tree.nodes[id]?.children ?? []);
}

/** The nodes from the first move to `id`. */
export function pathTo(tree: MoveTree, id: number): MoveNode[] {
	const path: MoveNode[] = [];
	for (let node = tree.nodes[id]; node; node = tree.nodes[node.parent]) {
		path.unshift(node);
	}
	return path;
}

/** Follow the main continuations to the end. */
function endOf(tree: MoveTree, id: number): number {
	const next = childrenOf(tree, id)[0];
	return next === undefined ? id : endOf(tree, next);
}

function withChildren(tree: MoveTree, id: number, children: readonly number[]): MoveTree {
	const node = tree.nodes[id];
	return node
		? { ...tree, nodes: { ...tree.nodes, [id]: { ...node, children } } }
		: { ...tree, first: children };
}

/** Show the position after a node; stepping forward then stays on its line. */
export function select(tree: MoveTree, id: number): MoveTree {
	const onLine = id === START || pathTo(tree, tree.tip).some((node) => node.id === id);
	return { ...tree, current: id, tip: onLine ? tree.tip : endOf(tree, id) };
}

/** Play a move from the current position: go on in the tree, or start a variation. */
export function playMove(tree: MoveTree, move: MoveOut): MoveTree {
	const siblings = childrenOf(tree, tree.current);
	const known = siblings.find((id) => tree.nodes[id]?.move.uci === move.uci);
	if (known !== undefined) {
		return select(tree, known);
	}
	const id = tree.nextId;
	const node: MoveNode = {
		id,
		ply: (tree.nodes[tree.current]?.ply ?? 0) + 1,
		move,
		parent: tree.current,
		children: [],
	};
	const grown = withChildren(tree, tree.current, [...siblings, id]);
	return {
		...grown,
		nodes: { ...grown.nodes, [id]: node },
		current: id,
		tip: id,
		nextId: id + 1,
	};
}

export function playMoves(tree: MoveTree, moves: readonly MoveOut[]): MoveTree {
	return moves.reduce(playMove, tree);
}

/** A game as the main line, with the position after `ply` moves on the board. */
export function startTree(moves: readonly MoveOut[], ply: number): MoveTree {
	return goToPly(playMoves(EMPTY, moves), ply);
}

/** Step along the current line. */
export function goToPly(tree: MoveTree, ply: number): MoveTree {
	return { ...tree, current: pathTo(tree, tree.tip)[ply - 1]?.id ?? START };
}

/** Whether a node belongs to a variation and not to the main line. */
export function inVariation(tree: MoveTree, id: number): boolean {
	return pathTo(tree, id).some((node) => childrenOf(tree, node.parent)[0] !== node.id);
}

/** Remove a move and everything after it; the position before it is shown if need be. */
export function removeFrom(tree: MoveTree, id: number): MoveTree {
	const node = tree.nodes[id];
	if (!node) {
		return tree;
	}
	const pruned = withChildren(
		tree,
		node.parent,
		childrenOf(tree, node.parent).filter((child) => child !== id),
	);
	const isGone = (other: number) => pathTo(tree, other).some((step) => step.id === id);
	const nodes = Object.fromEntries(
		Object.entries(pruned.nodes).filter(([key]) => !isGone(Number(key))),
	);
	const left = { ...pruned, nodes };
	return {
		...left,
		current: isGone(tree.current) ? node.parent : tree.current,
		tip: isGone(tree.tip) ? endOf(left, node.parent) : tree.tip,
	};
}
