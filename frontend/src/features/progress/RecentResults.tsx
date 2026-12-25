import { Link } from "react-router";

import { formatRelative } from "../../shared/ui/time";
import { type AttemptOut, splitOpeningLineId } from "./api";

const MODE_NAMES: Record<AttemptOut["mode"], string> = {
	learn: "Learn",
	practice: "Practice",
	mixed: "Mixed",
	review: "Review",
	play: "Random",
};

const RATING_TEXT: Record<NonNullable<AttemptOut["rating"]>, string> = {
	again: "Again",
	hard: "Hard",
	good: "Good",
	easy: "Easy",
};

function resultText(attempt: AttemptOut): string {
	if (attempt.failed) {
		return "Move shown";
	}
	const mistakes = `${String(attempt.mistakes)} mistake${attempt.mistakes === 1 ? "" : "s"}`;
	return attempt.hints_used > 0 ? `${mistakes}, ${String(attempt.hints_used)} hints` : mistakes;
}

/** The latest attempts with their result and FSRS rating. */
export function RecentResults({ attempts }: { attempts: readonly AttemptOut[] }) {
	if (attempts.length === 0) {
		return <p className="muted">No attempts yet. Finished lines will appear here.</p>;
	}
	return (
		<ul className="result-list" aria-label="Recent results">
			{attempts.map((attempt) => {
				const { courseId, lineId } = splitOpeningLineId(attempt.item_id);
				return (
					<li key={attempt.id}>
						<Link
							className="result-list__item"
							to={`/openings/${courseId}/train/${lineId}?mode=practice`}
						>
							<span className="result-list__name">
								<strong>{attempt.title}</strong>
								<span className="muted">{attempt.group_title}</span>
							</span>
							<span className="chip">{MODE_NAMES[attempt.mode]}</span>
							<span className="result-list__result">{resultText(attempt)}</span>
							{attempt.rating ? (
								<span className={`chip chip--rating chip--${attempt.rating}`}>
									{RATING_TEXT[attempt.rating]}
								</span>
							) : (
								<span className="chip">Not rated</span>
							)}
							<span className="muted result-list__time">
								{formatRelative(new Date(attempt.completed_at))}
							</span>
						</Link>
					</li>
				);
			})}
		</ul>
	);
}
