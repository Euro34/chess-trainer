import { Fragment, type ReactNode, useEffect, useState } from "react";
import { Link } from "react-router";

import { ChessBoard } from "../../shared/board/ChessBoard";
import { SIDE_NAMES } from "../openings/sideLabel";
import type { OpeningRow, ResultStats, SelectOpening } from "./api";
import {
	describeLabel,
	evaluationText,
	formatRatingDifference,
	formatPercent,
	formatScore,
	LABEL_NAMES,
} from "./format";
import { pageOf } from "./paging";
import { Pagination } from "./Pagination";
import { DEFAULT_SORT, nextSort, type Sort, type SortKey, sortRows } from "./sortOpenings";

interface OpeningTableProps {
	rows: readonly OpeningRow[];
	minGames: number;
	onSelect: SelectOpening;
}

// Short headers keep the table narrow; the text above the table explains each one.
const COLUMNS: readonly { key: SortKey; label: string }[] = [
	{ key: "name", label: "Opening" },
	{ key: "games", label: "Games" },
	{ key: "score", label: "Score" },
	{ key: "rating", label: "Elo vs. expected" },
	{ key: "evaluation", label: "Engine" },
];
const EVIDENCE = "Evidence";
// Families per page; a family's variations stay on its page.
const PAGE_SIZE = 10;

function columnLabel(key: SortKey): string {
	return COLUMNS.find((column) => column.key === key)?.label ?? "";
}

function ignoreMove(): void {
	// The preview board is for looking only.
}

interface OpeningTableRowProps {
	row: OpeningRow;
	text: string;
	/** The opening and side, for the Details button's accessible name. */
	name: string;
	className?: string;
	minGames: number;
	onDetails: (opener: HTMLElement) => void;
	/** The name cell: the name and its buttons on one line. */
	children: ReactNode;
}

/**
 * One table row. When the name is a known opening, hovering the name or focusing anything in
 * the row (Details included, so every row has a keyboard stop) shows its position; Escape
 * hides it again.
 */
function OpeningTableRow({
	row,
	text,
	name,
	className,
	minGames,
	onDetails,
	children,
}: OpeningTableRowProps) {
	const [previewing, setPreviewing] = useState(false);
	const show = () => {
		setPreviewing(true);
	};
	const hide = () => {
		setPreviewing(false);
	};
	const fen = row.preview_fen ?? null;
	// Escape hides the preview wherever focus is, also when it was opened by the pointer.
	useEffect(() => {
		if (!previewing) {
			return undefined;
		}
		const onKeyDown = (event: KeyboardEvent) => {
			if (event.key === "Escape") {
				setPreviewing(false);
			}
		};
		document.addEventListener("keydown", onKeyDown);
		return () => {
			document.removeEventListener("keydown", onKeyDown);
		};
	}, [previewing]);
	return (
		<tr className={className} onFocus={show} onBlur={hide}>
			<th scope="row" className="opening-name-cell" onMouseEnter={show} onMouseLeave={hide}>
				<span className="opening-name">{children}</span>
				{previewing && fen !== null && (
					// The name is already in the cell, so screen readers skip the picture.
					<span
						className="opening-preview"
						aria-hidden="true"
						data-testid="opening-preview"
					>
						<ChessBoard
							fen={fen}
							orientation={row.color}
							canMove={false}
							onMove={ignoreMove}
							label={`Position of ${text}`}
							animationMs={0}
						/>
						<span className="opening-preview__caption">{text}</span>
					</span>
				)}
			</th>
			<Cells row={row} minGames={minGames} />
			<td className="opening-table__details">
				<DetailsButton name={name} onClick={onDetails} />
			</td>
		</tr>
	);
}

/** The opening's name: a link to our course for it when we have one. Long names are cut short. */
function OpeningName({ row, text }: { row: OpeningRow; text: string }) {
	if (!row.course) {
		return (
			<span className="opening-name__text" title={text}>
				{text}
			</span>
		);
	}
	return (
		<Link
			className="opening-name__text"
			to={`/openings/${row.course.course_id}`}
			title={`${text} (our course: ${row.course.course_name})`}
			aria-label={`${text} (our course: ${row.course.course_name})`}
		>
			{text}
		</Link>
	);
}

function DetailsButton({
	name,
	onClick,
}: {
	name: string;
	onClick: (opener: HTMLElement) => void;
}) {
	return (
		<button
			type="button"
			className="button button--small"
			aria-label={`Details for ${name}`}
			onClick={(event) => {
				onClick(event.currentTarget);
			}}
		>
			Details
		</button>
	);
}

const LABEL_CHIPS: Record<OpeningRow["stats"]["label"], string> = {
	strong: "chip chip--good",
	needs_work: "chip chip--bad",
	too_few_games: "chip",
	no_clear_difference: "chip",
};

/** The evidence label; the reason shows on hover and is read by screen readers. */
export function LabelChip({ stats, minGames }: { stats: ResultStats; minGames: number }) {
	const reason = describeLabel(stats, minGames);
	return (
		<span className={LABEL_CHIPS[stats.label]} title={reason}>
			{LABEL_NAMES[stats.label]}
			<span className="visually-hidden">: {reason}</span>
		</span>
	);
}

function variationKey(row: OpeningRow): string {
	return `${row.color}|${row.family}|${row.variation ?? ""}`;
}

function Cells({ row, minGames }: { row: OpeningRow; minGames: number }) {
	const { stats } = row;
	return (
		<>
			<td data-label={columnLabel("games")}>{stats.games}</td>
			<td
				data-label={columnLabel("score")}
				title={`${formatPercent(stats.win_rate)} of games won`}
			>
				<span className="nowrap">{formatScore(stats.score)}</span>
				<span className="muted table-sub">
					{stats.wins}W {stats.draws}D {stats.losses}L
				</span>
			</td>
			<td data-label={columnLabel("rating")}>
				<span className="nowrap">{formatRatingDifference(stats.rating_difference)}</span>
				{stats.rating_difference.n < stats.games && (
					<span className="muted table-sub">
						{stats.rating_difference.n} games with ratings
					</span>
				)}
			</td>
			<td data-label={columnLabel("evaluation")}>{evaluationText(row.evaluation)}</td>
			<td data-label={EVIDENCE}>
				<LabelChip stats={stats} minGames={minGames} />
			</td>
		</>
	);
}

/** Openings by colour and family; each family opens into its variations. */
export function OpeningTable({ rows, minGames, onSelect }: OpeningTableProps) {
	const [sort, setSort] = useState<Sort>(DEFAULT_SORT);
	const [pageIndex, setPageIndex] = useState(0);
	const [open, setOpen] = useState<ReadonlySet<string>>(new Set());
	const toggle = (key: string) => {
		const next = new Set(open);
		if (!next.delete(key)) {
			next.add(key);
		}
		setOpen(next);
	};

	const page = pageOf(sortRows(rows, sort), pageIndex, PAGE_SIZE);

	return (
		<>
			<div className="stack-wrap">
				<table className="data-table opening-table stack-table">
					<caption className="visually-hidden">
						Openings you reached, by colour. Column headers sort the table.
					</caption>
					{/* Fixed widths, so the columns stay put from page to page. */}
					<colgroup>
						<col />
						{COLUMNS.slice(1).map((column) => (
							<col
								key={column.key}
								className={`opening-table__col opening-table__col--${column.key}`}
							/>
						))}
						<col className="opening-table__col opening-table__col--evidence" />
						<col className="opening-table__col opening-table__col--details" />
					</colgroup>
					<thead>
						<tr>
							{COLUMNS.map((column) => (
								<th
									key={column.key}
									scope="col"
									aria-sort={sort.key === column.key ? sort.direction : "none"}
								>
									<button
										type="button"
										className="sort-button"
										onClick={() => {
											setSort(nextSort(sort, column.key));
											setPageIndex(0);
										}}
									>
										{column.label}
										<span aria-hidden="true">
											{sort.key === column.key
												? sort.direction === "ascending"
													? " ▲"
													: " ▼"
												: ""}
										</span>
									</button>
								</th>
							))}
							<th scope="col">{EVIDENCE}</th>
							<th scope="col">
								<span className="visually-hidden">Details</span>
							</th>
						</tr>
					</thead>
					<tbody>
						{page.items.map((row) => {
							const key = variationKey(row);
							const expanded = open.has(key);
							const name = `${row.family} as ${SIDE_NAMES[row.color]}`;
							return (
								<Fragment key={key}>
									<OpeningTableRow
										row={row}
										text={row.family}
										name={name}
										minGames={minGames}
										onDetails={(opener) => {
											onSelect(
												{ color: row.color, family: row.family },
												opener,
											);
										}}
									>
										{row.variations.length > 0 && (
											<button
												type="button"
												className="button button--quiet button--small"
												aria-expanded={expanded}
												aria-label={`${expanded ? "Hide" : "Show"} variations of ${name}`}
												onClick={() => {
													toggle(key);
												}}
											>
												{expanded ? "▾" : "▸"}
											</button>
										)}
										<OpeningName row={row} text={row.family} />
										<span className={`side-badge side-badge--${row.color}`}>
											{SIDE_NAMES[row.color]}
										</span>
									</OpeningTableRow>
									{expanded &&
										sortRows(row.variations, sort).map((variation) => {
											const text =
												variation.variation ??
												`${row.family} (no variation named)`;
											return (
												<OpeningTableRow
													key={variationKey(variation)}
													className="opening-table__variation"
													row={variation}
													text={text}
													name={`${text} as ${SIDE_NAMES[row.color]}`}
													minGames={minGames}
													onDetails={(opener) => {
														onSelect(
															{
																color: row.color,
																family: row.family,
																variation:
																	variation.variation ?? "",
															},
															opener,
														);
													}}
												>
													<OpeningName row={variation} text={text} />
												</OpeningTableRow>
											);
										})}
								</Fragment>
							);
						})}
					</tbody>
				</table>
			</div>
			<Pagination
				page={page}
				label="Opening table pages"
				itemName="openings"
				onChange={setPageIndex}
			/>
		</>
	);
}
