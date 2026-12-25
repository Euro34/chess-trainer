import { describe, expect, it } from "vitest";

import type { MoveOut } from "../api";
import {
	goToPly,
	inVariation,
	type MoveTree,
	pathTo,
	playMove,
	playMoves,
	removeFrom,
	select,
	START,
	startTree,
} from "./moveTree";

const move = (uci: string): MoveOut => ({ uci, san: uci });
const [E4, E5, NF3, C5] = ["e2e4", "e7e5", "g1f3", "c7c5"].map(move) as [
	MoveOut,
	MoveOut,
	MoveOut,
	MoveOut,
];
const names = (tree: MoveTree, id: number) => pathTo(tree, id).map((node) => node.move.uci);
const game = (ply: number) => startTree([E4, E5, NF3], ply);

describe("moveTree", () => {
	it("starts with the game and the position shown in it", () => {
		const tree = game(1);
		expect(names(tree, tree.current)).toEqual(["e2e4"]);
		expect(names(tree, tree.tip)).toEqual(["e2e4", "e7e5", "g1f3"]);
		expect(startTree([], 0).current).toBe(START);
	});

	it("goes on along the game when its own move is played", () => {
		const tree = playMove(game(1), E5);
		expect(tree.nextId).toBe(game(1).nextId);
		expect(names(tree, tree.tip)).toEqual(["e2e4", "e7e5", "g1f3"]);
	});

	it("starts a variation and steps through it", () => {
		const tree = playMoves(game(1), [C5, NF3]);
		expect(names(tree, tree.tip)).toEqual(["e2e4", "c7c5", "g1f3"]);
		expect(inVariation(tree, tree.current)).toBe(true);
		const back = goToPly(tree, 1);
		expect(names(back, back.current)).toEqual(["e2e4"]);
		expect(inVariation(back, back.current)).toBe(false);
		// Forward stays on the line that was looked at last.
		const forward = goToPly(back, 2);
		expect(names(forward, forward.current)).toEqual(["e2e4", "c7c5"]);
	});

	it("follows the line of a selected move to its end", () => {
		const tree = playMove(game(1), C5);
		const e5 = Object.values(tree.nodes).find((node) => node.move.uci === "e7e5");
		const selected = select(tree, e5?.id ?? START);
		expect(names(selected, selected.tip)).toEqual(["e2e4", "e7e5", "g1f3"]);
	});

	it("removes a variation and returns to the move before it", () => {
		const tree = playMoves(game(1), [C5, NF3]);
		const c5 = pathTo(tree, tree.current)[1];
		const removed = removeFrom(tree, c5?.id ?? START);
		expect(names(removed, removed.current)).toEqual(["e2e4"]);
		expect(names(removed, removed.tip)).toEqual(["e2e4", "e7e5", "g1f3"]);
		expect(Object.keys(removed.nodes)).toHaveLength(3);
	});

	it("removes the whole game", () => {
		const removed = removeFrom(game(3), 1);
		expect(removed).toMatchObject({ first: [], current: START, tip: START, nodes: {} });
	});
});
