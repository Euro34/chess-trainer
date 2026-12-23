import { Fragment, useState } from "react";
import { Link } from "react-router";

import { SIDE_NAMES } from "../openings/sideLabel";
import type { OpeningRow, OpeningSelection, ResultStats } from "./api";
import {
	describeLabel,
	evaluationText,
	formatPerformance,
	formatPercent,
	formatScore,
	LABEL_NAMES,
} from "./format";
import { DEFAULT_SORT, nextSort, type Sort, type SortKey, sortRows } from "./sortOpenings";

interface OpeningTableProps {
	rows: readonly OpeningRow[];
	minGames: number;
	onSelect: (selection: OpeningSelection) => void;
}

// Short headers keep the table narrow; the text above the table explains each one.
const COLUMNS: readonly { key: SortKey; label: string }[] = [
	{ key: "name", label: "Opening" },
	{ key: "games", label: "Games" },
	{ key: "score", label: "Score" },
	{ key: "performance", label: "Vs. expected" },
	{ key: "evaluation", label: "Engine" },
];
const EVIDENCE = "Evidence";

function columnLabel(key: SortKey): string {
	return COLUMNS.find((column) => column.key === key)?.label ?? "";
}

/** The opening's name: a link to our course for it when we have one. */
function OpeningName({ row, text }: { row: OpeningRow; text: string }) {
	if (!row.course) {
		return <span className="opening-name__text">{text}</span>;
	}
	return (
		<Link
			className="opening-name__text"
			to={`/openings/${row.course.course_id}`}
			title={`Our course: ${row.course.course_name}`}
			aria-label={`${text} (our course: ${row.course.course_name})`}
		>
			{text}
		</Link>
	);
}

function DetailsButton({ name, onClick }: { name: string; onClick: () => void }) {
	return (
		<button
			type="button"
			className="button button--small"
			aria-label={`Details for ${name}`}
			onClick={onClick}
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
			<td data-label={columnLabel("score")}>
				<span className="nowrap">{formatScore(stats.score)}</span>
				<span className="muted table-sub">
					{stats.wins}W {stats.draws}D {stats.losses}L · {formatPercent(stats.win_rate)}{" "}
					won
				</span>
			</td>
			<td data-label={columnLabel("performance")}>
				<span className="nowrap">{formatPerformance(stats.performance)}</span>
				{stats.performance.n < stats.games && (
					<span className="muted table-sub">
						{stats.performance.n} games with ratings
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
	const [open, setOpen] = useState<ReadonlySet<string>>(new Set());
	const toggle = (key: string) => {
		const next = new Set(open);
		if (!next.delete(key)) {
			next.add(key);
		}
		setOpen(next);
	};

	return (
		<div className="stack-wrap">
			<table className="data-table opening-table stack-table">
				<caption className="visually-hidden">
					Openings you reached, by colour. Column headers sort the table.
				</caption>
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
					</tr>
				</thead>
				<tbody>
					{sortRows(rows, sort).map((row) => {
						const key = variationKey(row);
						const expanded = open.has(key);
						const name = `${row.family} as ${SIDE_NAMES[row.color]}`;
						return (
							<Fragment key={key}>
								<tr>
									<th scope="row">
										<span className="opening-name">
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
											<span className={`chip chip--side chip--${row.color}`}>
												{SIDE_NAMES[row.color]}
											</span>
											<DetailsButton
												name={name}
												onClick={() => {
													onSelect({
														color: row.color,
														family: row.family,
													});
												}}
											/>
										</span>
									</th>
									<Cells row={row} minGames={minGames} />
								</tr>
								{expanded &&
									sortRows(row.variations, sort).map((variation) => (
										<tr
											key={variationKey(variation)}
											className="opening-table__variation"
										>
											<th scope="row">
												<span className="opening-name">
													<OpeningName
														row={variation}
														text={
															variation.variation ??
															`${row.family} (no variation named)`
														}
													/>
													<DetailsButton
														name={`${variation.variation ?? `${row.family} (no variation named)`} as ${SIDE_NAMES[row.color]}`}
														onClick={() => {
															onSelect({
																color: row.color,
																family: row.family,
																variation:
																	variation.variation ?? "",
															});
														}}
													/>
												</span>
											</th>
											<Cells row={variation} minGames={minGames} />
										</tr>
									))}
							</Fragment>
						);
					})}
				</tbody>
			</table>
		</div>
	);
}
