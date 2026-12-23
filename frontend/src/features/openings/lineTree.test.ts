import { describe, expect, it } from "vitest";

import { COURSE, LINE } from "../../test/fixtures";
import type { LineListItem } from "./api";
import { buildLineTree, relatedLines } from "./lineTree";

function line(id: string, parent: string | null): LineListItem {
	return {
		id,
		name: id,
		kind: parent ? "side" : "main",
		parent_line_id: parent,
		branch_ply: parent ? 4 : null,
		branch_move: parent ? { uci: "d7d6", san: "d6" } : null,
		move_count: 6,
	};
}

describe("buildLineTree", () => {
	it("nests side lines under their parent, keeping the order", () => {
		const tree = buildLineTree([
			line("main", null),
			line("a", "main"),
			line("b", "a"),
			line("c", "main"),
		]);
		expect(tree.map((node) => node.line.id)).toEqual(["main"]);
		expect(tree[0]?.children.map((node) => node.line.id)).toEqual(["a", "c"]);
		expect(tree[0]?.children[0]?.children.map((node) => node.line.id)).toEqual(["b"]);
	});
});

describe("relatedLines", () => {
	it("lists side lines of the main line", () => {
		expect(relatedLines(COURSE, LINE).map((item) => item.id)).toEqual(["two-knights"]);
	});

	it("lists the parent and siblings of a side line", () => {
		const course = { ...COURSE, lines: [...COURSE.lines, line("sibling", "giuoco-piano")] };
		const side = { ...LINE, id: "two-knights", parent_line_id: "giuoco-piano" };
		expect(relatedLines(course, side).map((item) => item.id)).toEqual([
			"giuoco-piano",
			"sibling",
		]);
	});
});
