import type { CourseDetail, LineDetail, LineListItem } from "./api";

export interface LineNode {
	line: LineListItem;
	children: LineNode[];
}

/** Lines as a tree: side lines under the line they branch from, in line_order. */
export function buildLineTree(lines: readonly LineListItem[]): LineNode[] {
	const nodes = new Map(lines.map((line) => [line.id, { line, children: [] as LineNode[] }]));
	const roots: LineNode[] = [];
	for (const line of lines) {
		const node = nodes.get(line.id);
		const parent = line.parent_line_id ? nodes.get(line.parent_line_id) : undefined;
		if (!node) {
			continue;
		}
		if (parent) {
			parent.children.push(node);
		} else {
			roots.push(node);
		}
	}
	return roots;
}

/** Lines next to this one: its side lines, its parent, and lines branching from the same parent. */
export function relatedLines(course: CourseDetail, line: LineDetail): LineListItem[] {
	return course.lines.filter(
		(other) =>
			other.id !== line.id &&
			(other.parent_line_id === line.id ||
				other.id === line.parent_line_id ||
				(line.parent_line_id !== null && other.parent_line_id === line.parent_line_id)),
	);
}
