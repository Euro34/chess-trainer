import { Link } from "react-router";

import { formatRelative } from "../../../shared/ui/time";
import {
	type AttemptIn,
	openingLineId,
	splitOpeningLineId,
	useReviewQueue,
} from "../../progress/api";
import type { CourseDetail, LineDetail, TextOut } from "../api";
import { relatedLines } from "../lineTree";
import type { TrainingMode } from "../trainingMode";
import { EngineLines } from "./EngineLines";
import { ExplainedText } from "./ExplainedText";
import type { AttemptRecording } from "./useAttemptRecording";

interface LineCompleteProps {
	course: CourseDetail;
	line: LineDetail;
	/** The position where the line ends. */
	fen: string;
	mode: TrainingMode;
	mistakes: number;
	hintsUsed: number;
	failed: boolean;
	recording: AttemptRecording;
	onReplay: () => void;
}

function trainUrl(courseId: string, lineId: string, mode: TrainingMode): string {
	return `/openings/${courseId}/train/${lineId}?mode=${mode}`;
}

function plural(count: number, word: string): string {
	return count === 1 ? word : `${word}s`;
}

/** The third result: in Learn mode the moves were shown, so nothing is "learned" yet. */
function outcome(mode: TrainingMode, failed: boolean): { value: string; label: string } {
	if (failed) {
		return { value: "Not yet", label: "you asked to see a move" };
	}
	if (mode === "learn") {
		return { value: "Seen", label: "now practise it from memory" };
	}
	return { value: "Learned", label: "this attempt" };
}

function Stats({
	mode,
	mistakes,
	hintsUsed,
	failed,
}: Pick<LineCompleteProps, "mode" | "mistakes" | "hintsUsed" | "failed">) {
	const result = outcome(mode, failed);
	return (
		<ul className="stat-row" aria-label="Result">
			<li className={`stat ${mistakes === 0 ? "stat--ok" : "stat--bad"}`}>
				<strong className="stat__value">{mistakes}</strong>
				<span className="stat__label">{plural(mistakes, "mistake")}</span>
			</li>
			<li className="stat">
				<strong className="stat__value">{hintsUsed}</strong>
				<span className="stat__label">{plural(hintsUsed, "hint")}</span>
			</li>
			<li className={`stat ${failed ? "stat--bad" : "stat--ok"}`}>
				<strong className="stat__value">{result.value}</strong>
				<span className="stat__label">{result.label}</span>
			</li>
		</ul>
	);
}

/** Whether the attempt was saved, and when the line comes back for review. */
export function SaveStatus({
	mode,
	recording,
}: {
	mode: AttemptIn["mode"];
	recording: AttemptRecording;
}) {
	if (recording.status === "saving" || recording.status === "idle") {
		return (
			<p className="save-status" role="status">
				Saving this attempt…
			</p>
		);
	}
	if (recording.status === "error" || !recording.result) {
		return (
			<p className="save-status save-status--error" role="alert">
				This attempt could not be saved.{" "}
				<button type="button" className="button button--small" onClick={recording.retry}>
					Try again
				</button>
			</p>
		);
	}
	const { due } = recording.result.progress;
	if (mode === "learn" || due === null) {
		return (
			<p className="save-status" role="status">
				Saved. Learn mode does not schedule reviews: <strong>practise the line</strong> to
				start them.
			</p>
		);
	}
	return (
		<p className="save-status" role="status">
			Saved. Next review <strong>{formatRelative(new Date(due))}</strong>.
		</p>
	);
}

/** In review: the next due line, other than this one. */
function NextDue({ currentItemId, mode }: { currentItemId: string; mode: TrainingMode }) {
	const queue = useReviewQueue();
	const next = queue.data?.items.find((item) => item.item_id !== currentItemId);
	if (!next) {
		return (
			<Link className="button" to="/review">
				Back to the review queue
			</Link>
		);
	}
	const { courseId, lineId } = splitOpeningLineId(next.item_id);
	return (
		<Link className="button" to={trainUrl(courseId, lineId, mode)}>
			Next due: <strong>{next.title}</strong> <span aria-hidden="true">→</span>
		</Link>
	);
}

/** Says so when the last move is the engine's choice because no source lists it. */
function EngineChoiceNote({ line }: { line: LineDetail }) {
	const last = line.move_sources.at(-1);
	const move = line.moves.at(-1);
	if (!last?.engine_choice || !move) {
		return null;
	}
	return (
		<p className="engine-choice-note">
			The final move, <strong>{move.san}</strong>, is the engine&apos;s choice: no opening
			source lists an answer here, so Stockfish&apos;s best move was used.
		</p>
	);
}

function ExplanationCard({ title, text }: { title: string; text: TextOut }) {
	return (
		<article className="explain-card">
			<h3 className="explain-card__title">{title}</h3>
			<ExplainedText text={text.text} provenance={text.provenance} />
		</article>
	);
}

/** What a finished line explains: why it works, the plans, and the engine's view from there. */
export function LineExplanation({ line, fen }: { line: LineDetail; fen: string }) {
	const { summary } = line;
	return (
		<>
			<ExplanationCard title="Why this is good" text={summary.why_good} />
			<ExplanationCard title="Main idea from here" text={summary.main_idea} />
			{summary.plans && <ExplanationCard title="Plans for both sides" text={summary.plans} />}
			<EngineChoiceNote line={line} />
			<EngineLines fen={fen} />
		</>
	);
}

/** The end of a line: the result, why the line works, and where to go next. */
export function LineComplete({
	course,
	line,
	fen,
	mode,
	mistakes,
	hintsUsed,
	failed,
	recording,
	onReplay,
}: LineCompleteProps) {
	const index = course.lines.findIndex((item) => item.id === line.id);
	const next = index >= 0 ? course.lines[index + 1] : undefined;
	const related = relatedLines(course, line);
	const perfect = mode !== "learn" && mistakes === 0 && hintsUsed === 0 && !failed;

	return (
		<section className="line-complete" aria-labelledby="line-complete-title">
			<div className="line-complete__hero">
				<span className="line-complete__check" aria-hidden="true">
					✓
				</span>
				<div>
					<p className="line-complete__kicker">
						{perfect ? "Perfect run" : "Line complete"}
					</p>
					<h2
						id="line-complete-title"
						className="line-complete__title"
						aria-label={`Line complete: ${line.name}`}
					>
						{line.name}
					</h2>
				</div>
			</div>
			<Stats mode={mode} mistakes={mistakes} hintsUsed={hintsUsed} failed={failed} />
			<SaveStatus mode={mode} recording={recording} />

			<div className="button-row">
				<button type="button" className="button button--primary" onClick={onReplay}>
					<span aria-hidden="true">↻</span> {mode === "mixed" ? "Play again" : "Replay"}
				</button>
				{mode === "review" && (
					<NextDue currentItemId={openingLineId(course.id, line.id)} mode={mode} />
				)}
				{next && mode !== "review" && mode !== "mixed" && (
					<Link className="button" to={trainUrl(course.id, next.id, mode)}>
						Next: <strong>{next.name}</strong> <span aria-hidden="true">→</span>
					</Link>
				)}
			</div>

			<LineExplanation line={line} fen={fen} />

			{related.length > 0 && (
				<nav aria-labelledby="related-title">
					<h3 id="related-title" className="line-complete__related-title">
						Related lines
					</h3>
					<ul className="pill-list">
						{related.map((item) => (
							<li key={item.id}>
								<Link className="pill" to={trainUrl(course.id, item.id, mode)}>
									{item.name}
								</Link>
							</li>
						))}
					</ul>
				</nav>
			)}
		</section>
	);
}
