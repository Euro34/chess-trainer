import { useLayoutEffect, useRef } from "react";

import type { Page } from "./paging";

interface PaginationProps {
	page: Page<unknown>;
	label: string;
	itemName: string;
	onChange: (index: number) => void;
}

/**
 * Previous and Next with the current position. The buttons use aria-disabled instead of
 * disabled, so focus stays on Next when it reaches the last page.
 *
 * The content above changes height between pages, which would move these buttons away
 * from the pointer (browsers without scroll anchoring, such as Safari, do this every time).
 * So after a page change the window scrolls to keep the buttons where they were on screen.
 */
export function Pagination({ page, label, itemName, onChange }: PaginationProps) {
	const nav = useRef<HTMLElement>(null);
	const topBeforeChange = useRef<number | null>(null);
	useLayoutEffect(() => {
		const before = topBeforeChange.current;
		topBeforeChange.current = null;
		if (before === null || !nav.current) {
			return;
		}
		window.scrollBy(0, nav.current.getBoundingClientRect().top - before);
	}, [page.index]);
	const go = (index: number) => {
		topBeforeChange.current = nav.current?.getBoundingClientRect().top ?? null;
		onChange(index);
	};
	if (page.count < 2) {
		return null;
	}
	const atStart = page.index === 0;
	const atEnd = page.index === page.count - 1;
	return (
		<nav ref={nav} className="pagination" aria-label={label}>
			<button
				type="button"
				className="button button--small"
				aria-disabled={atStart}
				onClick={() => {
					if (!atStart) {
						go(page.index - 1);
					}
				}}
			>
				<span aria-hidden="true">← </span>Previous
			</button>
			<p className="pagination__status" aria-live="polite">
				Page {page.index + 1} of {page.count}
				<span className="muted">
					{" "}
					({itemName} {page.first}–{page.last} of {page.total})
				</span>
			</p>
			<button
				type="button"
				className="button button--small"
				aria-disabled={atEnd}
				onClick={() => {
					if (!atEnd) {
						go(page.index + 1);
					}
				}}
			>
				Next<span aria-hidden="true"> →</span>
			</button>
		</nav>
	);
}
