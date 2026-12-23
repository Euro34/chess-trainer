import { Link } from "react-router";

import type { CourseDetail, LineDetail } from "../api";
import { relatedLines } from "../lineTree";
import type { TrainingMode } from "../trainingMode";
import { ExplainedText } from "./ExplainedText";

interface LineCompleteProps {
	course: CourseDetail;
	line: LineDetail;
	mode: TrainingMode;
	mistakes: number;
	hintsUsed: number;
	failed: boolean;
	onReplay: () => void;
}

function trainUrl(courseId: string, lineId: string, mode: TrainingMode): string {
	return `/openings/${courseId}/train/${lineId}?mode=${mode}`;
}

function resultSummary(mistakes: number, hintsUsed: number, failed: boolean): string {
	if (failed) {
		return "You asked to see a move, so this attempt counts as not yet learned.";
	}
	const mistakeText =
		mistakes === 0 ? "no mistakes" : `${String(mistakes)} mistake${mistakes === 1 ? "" : "s"}`;
	const hintText =
		hintsUsed === 0 ? "" : `, ${String(hintsUsed)} hint${hintsUsed === 1 ? "" : "s"}`;
	return `Finished with ${mistakeText}${hintText}.`;
}

/** The end of a line: the result, why the line works, and where to go next. */
export function LineComplete({
	course,
	line,
	mode,
	mistakes,
	hintsUsed,
	failed,
	onReplay,
}: LineCompleteProps) {
	const index = course.lines.findIndex((item) => item.id === line.id);
	const next = index >= 0 ? course.lines[index + 1] : undefined;
	const related = relatedLines(course, line);
	const { summary } = line;

	return (
		<section className="line-complete" aria-labelledby="line-complete-title">
			<h2 id="line-complete-title">
				<span aria-hidden="true">✓ </span>Line complete: {line.name}
			</h2>
			<p>{resultSummary(mistakes, hintsUsed, failed)}</p>

			<h3>Why this is good</h3>
			<ExplainedText text={summary.why_good.text} provenance={summary.why_good.provenance} />
			<h3>Main idea from here</h3>
			<ExplainedText
				text={summary.main_idea.text}
				provenance={summary.main_idea.provenance}
			/>
			{summary.plans && (
				<>
					<h3>Plans for both sides</h3>
					<ExplainedText
						text={summary.plans.text}
						provenance={summary.plans.provenance}
					/>
				</>
			)}

			<div className="button-row">
				<button type="button" className="button button--primary" onClick={onReplay}>
					Replay this line
				</button>
				{next && (
					<Link className="button" to={trainUrl(course.id, next.id, mode)}>
						Next line: {next.name}
					</Link>
				)}
			</div>

			{related.length > 0 && (
				<>
					<h3>Related lines</h3>
					<ul className="link-list">
						{related.map((item) => (
							<li key={item.id}>
								<Link to={trainUrl(course.id, item.id, mode)}>{item.name}</Link>
							</li>
						))}
					</ul>
				</>
			)}
		</section>
	);
}
