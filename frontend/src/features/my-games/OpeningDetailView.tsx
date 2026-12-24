import { useEffect, useRef, useState } from "react";
import { Link } from "react-router";

import { ChessBoard } from "../../shared/board/ChessBoard";
import { QueryState } from "../../shared/ui/QueryState";
import { plyInWords, SIDE_NAMES } from "../openings/sideLabel";
import { type OpeningDetail, type OpeningSelection, type TimeClass, useOpening } from "./api";
import {
	describeLabel,
	evaluationText,
	formatPawns,
	formatRatingDifference,
	formatScore,
	TIME_CLASS_NAMES,
} from "./format";
import { LabelChip } from "./OpeningTable";

const CENTIPAWNS_PER_PAWN = 100;
const DATE_FORMAT = new Intl.DateTimeFormat(undefined, { dateStyle: "medium" });
const RESULT_NAMES = { win: "Won", draw: "Draw", loss: "Lost" } as const;

interface OpeningDetailViewProps {
	username: string;
	minGames: number;
	selection: OpeningSelection;
	timeClass: TimeClass | undefined;
	onClose: () => void;
}

function trainUrl(courseId: string, lineId: string | null): string {
	return lineId ? `/openings/${courseId}/train/${lineId}?mode=practice` : `/openings/${courseId}`;
}

function noop() {
	// The boards here only show positions.
}

function Mistakes({ detail }: { detail: OpeningDetail }) {
	const [index, setIndex] = useState(0);
	const { mistakes } = detail;
	const shown = mistakes[index] ?? mistakes[0];
	if (!shown) {
		return (
			<p className="muted">
				{detail.row.evaluation.checked === 0
					? "Run the engine check to look for early mistakes."
					: "The engine found no move of yours in the first 10 moves that lost more than the limit."}
			</p>
		);
	}
	const orientation = detail.row.color;
	const arrows = [
		{
			from: shown.played.uci.slice(0, 2),
			to: shown.played.uci.slice(2, 4),
			kind: "reply" as const,
		},
		...(shown.best
			? [
					{
						from: shown.best.uci.slice(0, 2),
						to: shown.best.uci.slice(2, 4),
						kind: "expected" as const,
					},
				]
			: []),
	];
	return (
		<div className="mistakes">
			<div className="mistakes__board">
				<ChessBoard
					fen={shown.fen}
					orientation={orientation}
					canMove={false}
					onMove={noop}
					arrows={arrows}
					label={`Position before ${plyInWords(shown.ply)}. Red arrow: your move ${shown.played.san}.${shown.best ? ` Green arrow: the engine's choice ${shown.best.san}.` : ""}`}
				/>
				<p className="muted">
					<span className="legend legend--bad" aria-hidden="true" /> your move{" "}
					<span className="legend legend--good" aria-hidden="true" /> engine&apos;s choice
				</p>
			</div>
			<ol className="mistake-list" aria-label="Repeated mistakes">
				{mistakes.map((mistake, position) => (
					<li key={`${mistake.fen}|${mistake.played.uci}`}>
						<button
							type="button"
							className="mistake-list__item"
							aria-pressed={position === index}
							onClick={() => {
								setIndex(position);
							}}
						>
							<strong>{mistake.played.san}</strong> ({plyInWords(mistake.ply)}) in{" "}
							{mistake.count} {mistake.count === 1 ? "game" : "games"}, losing about{" "}
							{(mistake.average_loss_cp / CENTIPAWNS_PER_PAWN).toFixed(1)} pawns.
							{mistake.best && (
								<>
									{" "}
									The engine preferred <strong>{mistake.best.san}</strong>.
								</>
							)}
						</button>
					</li>
				))}
			</ol>
		</div>
	);
}

function Courses({ detail }: { detail: OpeningDetail }) {
	if (detail.courses.length === 0) {
		return (
			<p className="muted">None of these games reached the start of one of our courses.</p>
		);
	}
	return (
		<>
			{detail.courses.map((course) => (
				<p key={course.course_id}>
					<Link to={`/openings/${course.course_id}`}>{course.course_name}</Link>: reached
					in <strong>{course.entered}</strong> games. You left the course first in{" "}
					<strong>{course.left_by_me}</strong>, your opponent in{" "}
					<strong>{course.left_by_opponent}</strong>; {course.reached_line_end} reached
					the end of a line and {course.ended_in_course} ended while still in the course.
				</p>
			))}
			{detail.deviations.length > 0 && (
				<>
					<h4>Where you left the course</h4>
					<ul className="result-list">
						{detail.deviations.map((group) => (
							<li
								key={`${group.fen}|${group.played.uci}`}
								className="result-list__item"
							>
								<span>
									<strong>{group.played.san}</strong> instead of{" "}
									<strong>
										{group.course_moves.map((move) => move.san).join(" or ")}
									</strong>{" "}
									at {plyInWords(group.ply)} · {group.count}{" "}
									{group.count === 1 ? "game" : "games"}
								</span>
								<Link
									className="button button--small"
									to={trainUrl(group.course_id, group.line_id)}
								>
									Train this line
								</Link>
							</li>
						))}
					</ul>
				</>
			)}
			{detail.uncovered.length > 0 && (
				<>
					<h4>Opponent moves our courses do not cover</h4>
					<p className="muted">
						Ideas for side lines. Nothing is added automatically: a new line still needs
						a source for every move.
					</p>
					<ul className="result-list">
						{detail.uncovered.map((group) => (
							<li
								key={`${group.fen}|${group.played.uci}`}
								className="result-list__item"
							>
								<span>
									<strong>{group.played.san}</strong> at {plyInWords(group.ply)}{" "}
									(course covers{" "}
									{group.course_moves.map((move) => move.san).join(", ")}) ·{" "}
									{group.count} {group.count === 1 ? "game" : "games"}
								</span>
							</li>
						))}
					</ul>
				</>
			)}
		</>
	);
}

/** The game's opening without the family every game here shares: "Giuoco Piano". */
function shortOpening(opening: string | null, family: string): string {
	if (opening === null) {
		return "Unnamed";
	}
	const prefix = `${family}: `;
	return opening.startsWith(prefix) ? opening.slice(prefix.length) : opening;
}

function Games({ detail }: { detail: OpeningDetail }) {
	return (
		<div className="stack-wrap">
			<table className="data-table stack-table games-table">
				<caption className="visually-hidden">Games with this opening, newest first</caption>
				<thead>
					<tr>
						<th scope="col">Date</th>
						<th scope="col">Opponent</th>
						<th scope="col">Result</th>
						<th scope="col">Time class</th>
						<th scope="col">Opening</th>
						<th scope="col">Engine after move 10</th>
						<th scope="col">Game</th>
					</tr>
				</thead>
				<tbody>
					{detail.games.map((game) => (
						<tr key={game.url}>
							<td data-label="Date">{DATE_FORMAT.format(new Date(game.end_time))}</td>
							<td data-label="Opponent">
								{game.opponent}
								{game.opponent_rating !== null &&
									` (${String(game.opponent_rating)})`}
							</td>
							<td data-label="Result">
								{RESULT_NAMES[game.result]}
								<span className="muted table-sub">{game.termination}</span>
							</td>
							<td data-label="Time class">{TIME_CLASS_NAMES[game.time_class]}</td>
							<td data-label="Opening" className="games-table__opening">
								<span className="truncate" title={game.opening ?? "Unnamed"}>
									{shortOpening(game.opening, detail.row.family)}
								</span>
							</td>
							<td data-label="Engine after move 10">
								{!game.checked
									? "Not checked yet"
									: game.eval_mate !== null
										? `Mate in ${String(Math.abs(game.eval_mate))} ${game.eval_mate > 0 ? "for you" : "against you"}`
										: game.eval_cp !== null
											? formatPawns(game.eval_cp)
											: "–"}
							</td>
							<td data-label="Game">
								<a href={game.url} target="_blank" rel="noopener noreferrer">
									Open on Chess.com
									<span className="visually-hidden"> (new tab)</span>
								</a>
							</td>
						</tr>
					))}
				</tbody>
			</table>
		</div>
	);
}

/** Everything about one opening: results, engine findings, courses and games. */
export function OpeningDetailView({
	username,
	minGames,
	selection,
	timeClass,
	onClose,
}: OpeningDetailViewProps) {
	const detail = useOpening(username, selection, timeClass);
	const heading = useRef<HTMLHeadingElement>(null);
	const loaded = detail.data !== undefined;
	// The detail replaces the report, so move focus to its start...
	useEffect(() => {
		heading.current?.focus({ preventScroll: true });
	}, []);
	// ...and scroll there, again once the data arrives: while it loads, the page can be too
	// short to bring the heading to the top.
	useEffect(() => {
		heading.current?.scrollIntoView({ block: "start" });
	}, [loaded]);
	const title =
		selection.variation === undefined
			? selection.family
			: `${selection.family}: ${selection.variation || "no variation named"}`;
	return (
		<section className="panel opening-detail" aria-labelledby="opening-detail-title">
			<div className="opening-detail__header">
				<h2 id="opening-detail-title" ref={heading} tabIndex={-1}>
					{title} <span className="muted">as {SIDE_NAMES[selection.color]}</span>
				</h2>
				<button type="button" className="button button--small" onClick={onClose}>
					<span aria-hidden="true">← </span>Back to all openings
				</button>
			</div>
			<QueryState query={detail} what="opening">
				{(data) => (
					<>
						<div className="opening-overview">
							{data.row.preview_fen && (
								<figure className="opening-overview__board">
									<ChessBoard
										fen={data.row.preview_fen}
										orientation={selection.color}
										canMove={false}
										onMove={noop}
										label={`Position of ${title}, seen from ${SIDE_NAMES[selection.color]}'s side`}
										animationMs={0}
									/>
									<figcaption className="muted">
										The position this name describes
									</figcaption>
								</figure>
							)}
							<div className="opening-overview__text">
								<div className="stat-row">
									<p className="stat">
										<span className="stat__label">Games</span>
										<span className="stat__value">{data.row.stats.games}</span>
									</p>
									<p className="stat">
										<span className="stat__label">Won / drawn / lost</span>
										<span className="stat__value">
											{data.row.stats.wins} / {data.row.stats.draws} /{" "}
											{data.row.stats.losses}
										</span>
									</p>
									<p className="stat">
										<span className="stat__label">Score</span>
										<span className="stat__value">
											{formatScore(data.row.stats.score)}
										</span>
									</p>
									<p className="stat">
										<span className="stat__label">Elo vs. expected</span>
										<span className="stat__value">
											{formatRatingDifference(
												data.row.stats.rating_difference,
											)}
										</span>
									</p>
									<p className="stat">
										<span className="stat__label">Engine after move 10</span>
										<span className="stat__value">
											{evaluationText(data.row.evaluation)}
										</span>
									</p>
									<p className="stat">
										<span className="stat__label">Evidence</span>
										<span className="stat__value">
											<LabelChip stats={data.row.stats} minGames={minGames} />
										</span>
									</p>
								</div>
								<p className="muted">{describeLabel(data.row.stats, minGames)}</p>
								{data.row.evaluation.checked === 0 && (
									<p className="muted">
										The engine has not checked these games yet: use the Engine
										check above.
									</p>
								)}
								{data.row.eco_codes.length > 0 && (
									<p className="muted">
										ECO {data.row.eco_codes.length === 1 ? "code" : "codes"}{" "}
										{data.row.eco_codes.join(", ")}: the classes of the
										Encyclopaedia of Chess Openings these games fall under.
									</p>
								)}
								{(data.row.evaluation.mates_for_me > 0 ||
									data.row.evaluation.mates_against_me > 0) && (
									<p className="muted">
										Not in the average: the engine saw a forced mate for you in{" "}
										{data.row.evaluation.mates_for_me} and against you in{" "}
										{data.row.evaluation.mates_against_me} games.
									</p>
								)}
							</div>
						</div>
						<h3>Repeated early mistakes</h3>
						<Mistakes detail={data} />
						<h3>Our courses</h3>
						<Courses detail={data} />
						<h3>Games</h3>
						<Games detail={data} />
					</>
				)}
			</QueryState>
		</section>
	);
}
