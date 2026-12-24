import { Link } from "react-router";

import { ApiError } from "../../shared/api/client";
import { formatRelative } from "../../shared/ui/time";
import { SIDE_NAMES } from "../openings/sideLabel";
import {
	type ReportOut,
	type SelectOpening,
	type TimeClass,
	type TrainSuggestion,
	useCurrentJob,
	useStartAnalysis,
} from "./api";
import { formatRatingDifference, formatScore, TIME_CLASS_NAMES } from "./format";
import { OpeningTable } from "./OpeningTable";

const CENTIPAWNS_PER_PAWN = 100;

interface ReportViewProps {
	report: ReportOut;
	onTimeClass: (timeClass: TimeClass | undefined) => void;
	onSelect: SelectOpening;
}

function Freshness({ report }: { report: ReportOut }) {
	const { player } = report;
	const now = new Date();
	return (
		<p className="muted">
			Imported {formatRelative(new Date(player.last_import_at), now)}
			{player.data_updated_at &&
				`; Chess.com last updated this month's games ${formatRelative(new Date(player.data_updated_at), now)}`}
			. Chess.com refreshes its game archives with a delay (up to about a day), so your most
			recent games may be missing.
		</p>
	);
}

function TimeClassFilter({ report, onTimeClass }: Omit<ReportViewProps, "onSelect">) {
	if (report.time_classes.length < 2) {
		return null;
	}
	return (
		<fieldset className="segmented-field">
			<legend>Time class</legend>
			<div className="segmented">
				<label className="segmented__option">
					<input
						type="radio"
						name="report-time-class"
						checked={report.time_class === null}
						onChange={() => {
							onTimeClass(undefined);
						}}
					/>
					All
				</label>
				{report.time_classes.map((item) => (
					<label key={item.time_class} className="segmented__option">
						<input
							type="radio"
							name="report-time-class"
							checked={report.time_class === item.time_class}
							onChange={() => {
								onTimeClass(item.time_class);
							}}
						/>
						{TIME_CLASS_NAMES[item.time_class]} ({item.games})
					</label>
				))}
			</div>
		</fieldset>
	);
}

function Summary({ report, onSelect }: Omit<ReportViewProps, "onTimeClass">) {
	const mixed = report.time_class === null && report.time_classes.length > 1;
	return (
		<>
			{mixed && (
				<p className="notice">
					These results mix time classes (
					{report.time_classes
						.map((item) => `${TIME_CLASS_NAMES[item.time_class]} ${String(item.games)}`)
						.join(", ")}
					). Choose one above to compare like with like.
				</p>
			)}
			<div className="stat-panels">
				<article className="panel stat-panel">
					<h3 className="stat-panel__title">Games</h3>
					<p className="stat-panel__value">
						<strong>{report.games}</strong>
					</p>
					<p className="muted">
						Latest {report.player.requested_count} requested
						{report.player.rated_only ? ", rated only" : ""}
					</p>
				</article>
				{report.sides.map((side) => (
					<article key={side.color} className="panel stat-panel">
						<h3 className="stat-panel__title">As {SIDE_NAMES[side.color]}</h3>
						<p className="stat-panel__value">
							<strong>{formatScore(side.stats.score)}</strong>
						</p>
						<p className="muted">
							{side.stats.games} games · {side.stats.wins}W {side.stats.draws}D{" "}
							{side.stats.losses}L
						</p>
					</article>
				))}
			</div>
			<div className="stat-panels">
				{(["strongest", "weakest"] as const).map((which) => (
					<article key={which} className="panel stat-panel">
						<h3 className="stat-panel__title">
							{which === "strongest" ? "Strongest" : "Weakest"}
						</h3>
						{report[which].length === 0 ? (
							<p className="muted">
								None yet. An opening needs at least {report.min_games_for_label}{" "}
								games and a 95% interval entirely{" "}
								{which === "strongest" ? "above" : "below"} what the ratings
								predict.
							</p>
						) : (
							<ul className="plain-list">
								{report[which].map((item) => (
									<li key={`${item.color}|${item.family}`}>
										<button
											type="button"
											className="link-button"
											onClick={(event) => {
												onSelect(
													{ color: item.color, family: item.family },
													event.currentTarget,
												);
											}}
										>
											{item.family}
										</button>{" "}
										as {SIDE_NAMES[item.color]}:{" "}
										{formatRatingDifference(item.stats.rating_difference)} Elo
										over {item.stats.games} games
									</li>
								))}
							</ul>
						)}
					</article>
				))}
			</div>
		</>
	);
}

function SuggestionAction({
	suggestion,
	onSelect,
}: {
	suggestion: TrainSuggestion;
	onSelect: SelectOpening;
}) {
	if (suggestion.course_id) {
		const to = suggestion.line_id
			? `/openings/${suggestion.course_id}/train/${suggestion.line_id}?mode=practice`
			: `/openings/${suggestion.course_id}`;
		return (
			<Link className="button button--primary button--small" to={to}>
				{suggestion.line_id ? "Train this line" : "Open course"}
			</Link>
		);
	}
	const { family } = suggestion;
	if (family === null) {
		return null;
	}
	return (
		<button
			type="button"
			className="button button--small"
			onClick={(event) => {
				onSelect({ color: suggestion.color, family }, event.currentTarget);
			}}
		>
			Show opening
		</button>
	);
}

function TrainNext({ report, onSelect }: Omit<ReportViewProps, "onTimeClass">) {
	return (
		<section className="panel" aria-labelledby="train-next-title">
			<h2 id="train-next-title">Train next</h2>
			{report.train_next.length === 0 ? (
				<p className="muted">
					Nothing stands out yet. Suggestions appear when something repeats in at least
					two games or an opening clearly needs work.
					{report.analysis.checked === 0 && " Running the engine check can find more."}
				</p>
			) : (
				<ol className="suggestions">
					{report.train_next.map((suggestion) => (
						<li
							key={`${suggestion.kind}|${suggestion.title}|${suggestion.fen ?? suggestion.family ?? ""}`}
							className="suggestion"
						>
							<div>
								<h3 className="suggestion__title">{suggestion.title}</h3>
								<p>{suggestion.reason}</p>
							</div>
							<SuggestionAction suggestion={suggestion} onSelect={onSelect} />
						</li>
					))}
				</ol>
			)}
		</section>
	);
}

function EngineCheck({ report }: { report: ReportOut }) {
	const start = useStartAnalysis();
	const job = useCurrentJob().data?.job;
	const { analysis } = report;
	const busy = job?.status === "running" || start.isPending;
	const remaining = analysis.total - analysis.checked;
	return (
		<section className="panel" aria-labelledby="engine-check-title">
			<h2 id="engine-check-title">Engine check</h2>
			<p>
				Checked <strong>{analysis.checked}</strong> of {analysis.total} games.
			</p>
			<p className="muted">
				Stockfish evaluates your position after move {Math.ceil(analysis.eval_ply / 2)} and
				looks for your moves in the first moves that lose more than{" "}
				{(analysis.mistake_loss_cp / CENTIPAWNS_PER_PAWN).toFixed(1)} pawns. It runs in the
				background with its own engine ({analysis.nodes.toLocaleString()} nodes per
				position, one thread), so training stays fast. Results are stored, so each position
				is checked once.
			</p>
			{analysis.engine_available ? (
				<button
					type="button"
					className="button"
					disabled={busy || remaining === 0}
					onClick={() => {
						start.mutate(report.player.username);
					}}
				>
					{remaining === 0 ? "All games checked" : `Check ${String(remaining)} games`}
				</button>
			) : (
				<p className="notice">
					No chess engine is available, so the engine check cannot run.
				</p>
			)}
			{start.isError && (
				<p role="alert" className="save-status--error">
					{start.error instanceof ApiError
						? start.error.message
						: "The check could not start."}
				</p>
			)}
		</section>
	);
}

/** The report of one player: summary, suggestions, engine check and the opening table. */
export function ReportView({ report, onTimeClass, onSelect }: ReportViewProps) {
	return (
		<>
			<Freshness report={report} />
			<TimeClassFilter report={report} onTimeClass={onTimeClass} />
			<h2>Summary</h2>
			<Summary report={report} onSelect={onSelect} />
			<TrainNext report={report} onSelect={onSelect} />
			<EngineCheck report={report} />
			<h2>Openings</h2>
			{report.openings.length === 0 ? (
				<p className="muted">No games match.</p>
			) : (
				<>
					<p className="muted">
						<strong>Score</strong> counts a draw as half a win, with its 95% interval.{" "}
						<strong>Elo vs. expected</strong> is how many rating points above or below
						your own rating you played in that opening (your performance rating minus
						your rating, with its 95% interval, capped at ±800). Chess.com reports
						ratings after each game, so this is an approximation.{" "}
						<strong>Engine</strong> is the average evaluation of your position after
						move 10, in pawns (games averaged in brackets). Opening names in green link
						to our course for that opening.
					</p>
					<p className="muted">
						Evidence: <strong>Strong</strong> or <strong>Needs work</strong> only when
						the whole interval is above or below zero.{" "}
						<strong>No clear difference</strong> means enough games, but the results are
						within what luck can explain (a small edge can need hundreds of games to
						show). <strong>Too few games</strong> means fewer than{" "}
						{report.min_games_for_label}.
					</p>
					{/* A new time class starts the table on its first page again. */}
					<OpeningTable
						key={report.time_class ?? ""}
						rows={report.openings}
						minGames={report.min_games_for_label}
						onSelect={onSelect}
					/>
				</>
			)}
		</>
	);
}
