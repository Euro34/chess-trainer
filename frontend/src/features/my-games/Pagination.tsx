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
 */
export function Pagination({ page, label, itemName, onChange }: PaginationProps) {
	if (page.count < 2) {
		return null;
	}
	const atStart = page.index === 0;
	const atEnd = page.index === page.count - 1;
	return (
		<nav className="pagination" aria-label={label}>
			<button
				type="button"
				className="button button--small"
				aria-disabled={atStart}
				onClick={() => {
					if (!atStart) {
						onChange(page.index - 1);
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
						onChange(page.index + 1);
					}
				}}
			>
				Next<span aria-hidden="true"> →</span>
			</button>
		</nav>
	);
}
