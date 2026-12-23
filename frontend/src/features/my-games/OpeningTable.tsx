import { Fragment, useState } from "react";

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

const COLUMNS: readonly { key: SortKey; label: string }[] = [
	{ key: "name", label: "Opening" },
	{ key: "games", label: "Games" },
	{ key: "score", label: "Score (95% interval)" },
	{ key: "performance", label: "Vs. expected, points per 100 games" },
	{ key: "evaluation", label: "Engine after move 10" },
];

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
			<td>{stats.games}</td>
			<td>
				{formatScore(stats.score)}
				<span className="muted table-sub">
					{stats.wins}W {stats.draws}D {stats.losses}L · {formatPercent(stats.win_rate)}{" "}
					won
				</span>
			</td>
			<td>
				{formatPerformance(stats.performance)}
				{stats.performance.n < stats.games && (
					<span className="muted table-sub">
						{stats.performance.n} games with ratings
					</span>
				)}
			</td>
			<td>{evaluationText(row.evaluation)}</td>
			<td>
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
		<div className="table-scroll">
			<table className="data-table opening-table">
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
						<th scope="col">Evidence</th>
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
											<button
												type="button"
												className="link-button"
												onClick={() => {
													onSelect({
														color: row.color,
														family: row.family,
													});
												}}
											>
												{row.family}
											</button>
											<span className={`chip chip--side chip--${row.color}`}>
												{SIDE_NAMES[row.color]}
											</span>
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
												<button
													type="button"
													className="link-button"
													onClick={() => {
														onSelect({
															color: row.color,
															family: row.family,
															variation: variation.variation ?? "",
														});
													}}
												>
													{variation.variation ??
														`${row.family} (no variation named)`}
												</button>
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
