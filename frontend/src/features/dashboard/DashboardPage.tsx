import { Link } from "react-router";

import { formatRelative, isDueToday } from "../../shared/ui/time";
import { QueryState } from "../../shared/ui/QueryState";
import {
	type AttemptOut,
	type ProgressSummary,
	type Rating,
	splitOpeningLineId,
	useOpeningRatings,
	useProgressSummary,
} from "../progress/api";
import { RatingHistory } from "../progress/RatingHistory";
import { RecentResults } from "../progress/RecentResults";

function trainUrl(attempt: { item_id: string }, mode: string): string {
	const { courseId, lineId } = splitOpeningLineId(attempt.item_id);
	return `/openings/${courseId}/train/${lineId}?mode=${mode}`;
}

function DueCard({ summary }: { summary: ProgressSummary }) {
	const now = new Date();
	const laterToday = summary.items.filter(
		(item) => item.status !== "due" && item.due !== null && isDueToday(new Date(item.due), now),
	).length;
	return (
		<article className="panel stat-panel">
			<h2 className="stat-panel__title">Due for review</h2>
			<p className="stat-panel__value">
				<strong>{summary.due_count}</strong> {summary.due_count === 1 ? "line" : "lines"}{" "}
				now
			</p>
			{laterToday > 0 && (
				<p className="muted">
					<strong>{laterToday}</strong> more later today
				</p>
			)}
			{summary.due_count > 0 ? (
				<Link className="button button--primary" to="/review">
					Start review
				</Link>
			) : (
				<p className="muted">Nothing is due. Practise a line to start reviewing it.</p>
			)}
		</article>
	);
}

function ContinueCard({ last }: { last: AttemptOut | undefined }) {
	if (!last) {
		return (
			<article className="panel stat-panel">
				<h2 className="stat-panel__title">Get started</h2>
				<p>Pick an opening, learn a line with arrows, then practise it from memory.</p>
				<Link className="button button--primary" to="/openings">
					Browse openings
				</Link>
			</article>
		);
	}
	return (
		<article className="panel stat-panel">
			<h2 className="stat-panel__title">Continue</h2>
			<p className="stat-panel__value">
				<strong>{last.group_title}</strong>
			</p>
			<p className="muted">
				Last: {last.title}, {formatRelative(new Date(last.completed_at))}
			</p>
			<div className="button-row">
				<Link className="button button--primary" to={`/openings/${last.group_id}`}>
					Open course
				</Link>
				<Link className="button" to={trainUrl(last, "practice")}>
					Practise that line
				</Link>
			</div>
		</article>
	);
}

function LearnedCard({ summary }: { summary: ProgressSummary }) {
	return (
		<article className="panel stat-panel">
			<h2 className="stat-panel__title">Learned</h2>
			<p className="stat-panel__value">
				<strong>{summary.learned_count}</strong>{" "}
				{summary.learned_count === 1 ? "line" : "lines"}
			</p>
			<p className="muted">Lines in long-term review.</p>
		</article>
	);
}

function RatingCard({ side, rating }: { side: "White" | "Black"; rating: Rating }) {
	return (
		<article className="panel stat-panel">
			<h2 className="stat-panel__title">Rating as {side}</h2>
			<p className="stat-panel__value">
				<strong>{rating.rating}</strong>
			</p>
			<RatingHistory rating={rating} label={`Rating as ${side}`} />
			<p className="muted">
				{rating.games} rated {rating.games === 1 ? "game" : "games"}, started at{" "}
				{rating.start_rating}
			</p>
		</article>
	);
}

export function DashboardPage() {
	const summary = useProgressSummary();
	const ratings = useOpeningRatings().data;
	return (
		<section className="page" aria-labelledby="page-title">
			<h1 id="page-title">Dashboard</h1>
			<QueryState query={summary} what="progress">
				{(data) => (
					<>
						<div className="stat-panels">
							<DueCard summary={data} />
							<ContinueCard last={data.recent[0]} />
							<LearnedCard summary={data} />
							{ratings?.white && <RatingCard side="White" rating={ratings.white} />}
							{ratings?.black && <RatingCard side="Black" rating={ratings.black} />}
						</div>
						<h2>Recent results</h2>
						<RecentResults attempts={data.recent} />
					</>
				)}
			</QueryState>
		</section>
	);
}
