import { Link } from "react-router";

import { formatRelative } from "../../shared/ui/time";
import { QueryState } from "../../shared/ui/QueryState";
import { splitOpeningLineId, useReviewQueue } from "../progress/api";

function reviewUrl(itemId: string): string {
	const { courseId, lineId } = splitOpeningLineId(itemId);
	return `/openings/${courseId}/train/${lineId}?mode=review`;
}

export function ReviewPage() {
	const queue = useReviewQueue();
	return (
		<section className="page" aria-labelledby="page-title">
			<h1 id="page-title">Review</h1>
			<QueryState query={queue} what="review queue">
				{(data) => {
					const [first] = data.items;
					if (!first) {
						return (
							<div className="panel">
								<p>
									<strong>Nothing is due right now.</strong>
								</p>
								<p className="muted">
									{data.next_due_at
										? `The next line comes due ${formatRelative(new Date(data.next_due_at))}.`
										: "Lines enter review after you practise them."}
								</p>
								<Link className="button" to="/openings">
									Browse openings
								</Link>
							</div>
						);
					}
					return (
						<>
							<div className="panel review-start">
								<p className="stat-panel__value">
									<strong>{data.items.length}</strong>{" "}
									{data.items.length === 1 ? "line is" : "lines are"} due
								</p>
								<p className="muted">
									No arrows. Each result schedules the line's next review.
								</p>
								<Link
									className="button button--primary"
									to={reviewUrl(first.item_id)}
								>
									Start review
								</Link>
							</div>
							<ul className="result-list" aria-label="Due lines">
								{data.items.map((item) => (
									<li key={item.item_id}>
										<Link
											className="result-list__item"
											to={reviewUrl(item.item_id)}
										>
											<span className="result-list__name">
												<strong>{item.title}</strong>
												<span className="muted">{item.group_title}</span>
											</span>
											<span className="muted result-list__time">
												{item.due
													? `Due ${formatRelative(new Date(item.due))}`
													: ""}
											</span>
										</Link>
									</li>
								))}
							</ul>
						</>
					);
				}}
			</QueryState>
		</section>
	);
}
