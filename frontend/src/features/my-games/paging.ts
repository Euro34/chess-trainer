export interface Page<T> {
	items: readonly T[];
	/** Zero-based, always within the pages that exist. */
	index: number;
	count: number;
	first: number;
	last: number;
	total: number;
}

/** The items on one page; an index past the end shows the last page. */
export function pageOf<T>(items: readonly T[], index: number, size: number): Page<T> {
	const count = Math.max(1, Math.ceil(items.length / size));
	const current = Math.min(Math.max(index, 0), count - 1);
	const start = current * size;
	const shown = items.slice(start, start + size);
	return {
		items: shown,
		index: current,
		count,
		first: start + 1,
		last: start + shown.length,
		total: items.length,
	};
}
