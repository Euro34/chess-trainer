import { type ReactNode, useEffect, useRef } from "react";
import { Link } from "react-router";

import { QueryState } from "../../../shared/ui/QueryState";
import {
	type MoveOut,
	type PlayGradeResponse,
	type PlayProgress,
	type PlayQuiz,
	useLine,
} from "../api";
import { OpeningCourse } from "../CourseLink";
import { EngineLines } from "../trainer/EngineLines";
import { ExplainedText } from "../trainer/ExplainedText";
import { formatScore } from "../trainer/feedback";
import { LineExplanation, SaveStatus } from "../trainer/LineComplete";
import type { AttemptRecording } from "../trainer/useAttemptRecording";
import type { PlayAnswers } from "./PlayQuestions";
import type { PartResult, PlayState } from "./playState";
import { BAND_LABELS, FACTOR_LABELS } from "./playText";

function partText({ mistakes, hints, failed }: PartResult): string {
	const parts = [mistakes === 1 ? "1 mistake" : `${String(mistakes)} mistakes`];
	if (hints > 0) {
		parts.push(hints === 1 ? "1 hint" : `${String(hints)} hints`);
	}
	if (failed) {
		parts.push("move shown");
	}
	return parts.join(", ");
}

function Tile({ label, value, good }: { label: string; value: string; good: boolean | null }) {
	const tone = good === null ? "" : good ? " stat--ok" : " stat--bad";
	return (
		<li className={`stat${tone}`}>
			<span className="stat__label">{label}</span>
			<strong className="stat__value play-result__value">{value}</strong>
		</li>
	);
}

interface PartTileProps {
	label: string;
	part: PartResult;
	/** The user's move that left the repertoire, if that is how this part ended. */
	leftWith?: MoveOut | null;
}

function PartTile({ label, part, leftWith = null }: PartTileProps) {
	const text = partText(part);
	return (
		<Tile
			label={label}
			value={leftWith ? `${text}, left with ${leftWith.san}` : text}
			good={part.mistakes === 0 && part.hints === 0 && !part.failed && !leftWith}
		/>
	);
}

interface AnswerCardProps {
	title: string;
	/** Null when the answer could not be graded. */
	correct: boolean | null;
	given: string;
	children: ReactNode;
}

function AnswerCard({ title, correct, given, children }: AnswerCardProps) {
	const verdict =
		correct === null
			? { symbol: "?", text: "Not graded", tone: "" }
			: correct
				? { symbol: "✓", text: "Right", tone: " chip--ok" }
				: { symbol: "✗", text: "Not quite", tone: " chip--bad" };
	return (
		<article className="explain-card">
			<h3 className="explain-card__title">{title}</h3>
			<p className="chip-row">
				<span className={`chip${verdict.tone}`}>
					<span aria-hidden="true">{verdict.symbol}</span> {verdict.text}
				</span>
				<span>
					You said: <strong>{given}</strong>
				</span>
			</p>
			{children}
		</article>
	);
}

interface PlayResultProps {
	state: PlayState;
	ending: PlayProgress;
	fen: string;
	answers: PlayAnswers;
	grade: PlayGradeResponse;
	recording: AttemptRecording;
	onPlayAgain: () => void;
	onChangeSide: () => void;
}

/** The end of a game: three separate results, the graded answers, and what was played. */
export function PlayResult({
	state,
	ending,
	fen,
	answers,
	grade,
	recording,
	onPlayAgain,
	onChangeSide,
}: PlayResultProps) {
	const { line } = ending;
	const heading = useRef<HTMLHeadingElement>(null);
	useEffect(() => {
		heading.current?.focus();
	}, []);
	const graded = [grade.evaluation, grade.factor, grade.plan].filter((part) => part !== null);
	const right = graded.filter((part) => part.correct).length;

	return (
		<section className="line-complete" aria-labelledby="play-result-title">
			<div className="line-complete__hero">
				<div>
					<p className="line-complete__kicker">
						{line ? line.course_name : "Outside your repertoire"}
					</p>
					<h2
						id="play-result-title"
						ref={heading}
						tabIndex={-1}
						className="line-complete__title"
					>
						{line?.line_name ??
							state.opening?.name ??
							(state.surprise ? "You answered the surprise" : "Your own opening")}
					</h2>
				</div>
			</div>
			<ul className="stat-row play-result__tiles" aria-label="Result">
				<PartTile label="Memory" part={state.memory} leftWith={state.leftWith} />
				{!line && (
					<PartTile
						label={state.surprise ? "Surprise" : "After leaving"}
						part={state.response}
					/>
				)}
				<Tile
					label="Understanding"
					value={
						graded.length > 0
							? `${String(right)} of ${String(graded.length)} right`
							: "Not graded"
					}
					good={graded.length > 0 ? right === graded.length : null}
				/>
			</ul>
			{line ? (
				<SaveStatus mode="play" recording={recording} />
			) : (
				<p className="save-status">
					Only finished lines of your courses are saved, so this game does not change your
					reviews.
				</p>
			)}
			<div className="button-row">
				<button type="button" className="button button--primary" onClick={onPlayAgain}>
					<span aria-hidden="true">↻</span> Play again
				</button>
				<button type="button" className="button" onClick={onChangeSide}>
					Change side
				</button>
				{line && (
					<Link
						className="button"
						to={`/openings/${line.course_id}/train/${line.line_id}?mode=view`}
					>
						View this line
					</Link>
				)}
				{line && (
					<Link className="button" to={`/openings/${line.course_id}`}>
						Open the course
					</Link>
				)}
			</div>

			{!line && state.opening && <OpeningCourse opening={state.opening} />}

			<EvaluationCard answers={answers} grade={grade.evaluation} />
			{ending.quiz && <QuizCards quiz={ending.quiz} answers={answers} grade={grade} />}
			{line ? (
				<PlayedLineText courseId={line.course_id} lineId={line.line_id} fen={fen} />
			) : (
				<EngineLines fen={fen} />
			)}
		</section>
	);
}

function EvaluationCard({
	answers,
	grade,
}: {
	answers: PlayAnswers;
	grade: PlayGradeResponse["evaluation"];
}) {
	const near = grade?.correct === true && grade.band !== answers.evaluation;
	return (
		<AnswerCard
			title="How do you stand?"
			correct={grade?.correct ?? null}
			given={BAND_LABELS[answers.evaluation]}
		>
			{grade ? (
				<p>
					The engine gives <strong>{formatScore(grade.score_cp, grade.mate)}</strong> from
					your side: <strong>{BAND_LABELS[grade.band]}</strong>.
					{near && " It is close to the limit, so your answer counts too."}
				</p>
			) : (
				<p>The engine is not available, so this answer could not be checked.</p>
			)}
		</AnswerCard>
	);
}

function QuizCards({
	quiz,
	answers,
	grade,
}: {
	quiz: PlayQuiz;
	answers: PlayAnswers;
	grade: PlayGradeResponse;
}) {
	return (
		<>
			{grade.factor && answers.factor && (
				<AnswerCard
					title="What matters most here?"
					correct={grade.factor.correct}
					given={FACTOR_LABELS[answers.factor]}
				>
					<p>
						Best answer:{" "}
						<strong>
							{grade.factor.answers.map((item) => FACTOR_LABELS[item]).join(" or ")}
						</strong>
					</p>
					<ExplainedText {...grade.factor.why} />
				</AnswerCard>
			)}
			{grade.plan && answers.plan !== null && (
				<AnswerCard
					title="How should you play on?"
					correct={grade.plan.correct}
					given={quiz.plans[answers.plan] ?? ""}
				>
					{!grade.plan.correct && (
						<p>
							Best answer: <strong>{quiz.plans[grade.plan.answer]}</strong>
						</p>
					)}
					<ExplainedText {...grade.plan.why} />
				</AnswerCard>
			)}
		</>
	);
}

function PlayedLineText({
	courseId,
	lineId,
	fen,
}: {
	courseId: string;
	lineId: string;
	fen: string;
}) {
	const query = useLine(courseId, lineId);
	return (
		<QueryState query={query} what="line">
			{(line) => <LineExplanation line={line} fen={fen} />}
		</QueryState>
	);
}
