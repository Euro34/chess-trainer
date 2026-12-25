import type { ReviewedMove, TheoryMove } from "../api";
import { CourseLink } from "../CourseLink";
import { ProvenanceBadge } from "../trainer/ExplainedText";
import { formatScore } from "../trainer/feedback";
import { moveCost, playedBy, VERDICTS } from "./reviewText";

/** "3. Bc4" or "3... Nf6". */
function moveName({ ply, move }: ReviewedMove): string {
	const dots = ply % 2 === 1 ? "." : "...";
	return `${String(Math.ceil(ply / 2))}${dots} ${move.san}`;
}

interface MoveDetailProps {
	reviewed: ReviewedMove;
	/** In free analysis: the side that moved, "White". Otherwise the move is the user's or the bot's. */
	mover?: string;
}

/** One move explained: theory first, then what it costs. */
export function MoveDetail({ reviewed, mover }: MoveDetailProps) {
	const { verdict, theory, theory_moves: theoryMoves, mistake, engine, by_user } = reviewed;
	const others = theoryMoves.filter(({ move }) => move.uci !== reviewed.move.uci);
	const mark = verdict && VERDICTS[verdict];
	return (
		<article className="explain-card move-detail">
			<h4 className="explain-card__title">
				{moveName(reviewed)}{" "}
				{mark ? (
					<span className={`move-mark move-mark--${mark.tone}`}>
						<span aria-hidden="true">{mark.symbol}</span> {mark.label}
					</span>
				) : (
					<span className="muted">Your opponent&apos;s move</span>
				)}
			</h4>
			{theory ? (
				<InTheory theory={theory} />
			) : (
				<p>It is not in your courses or the opening table.</p>
			)}
			{mistake && (
				<>
					<p>
						<strong>{mistake.title}.</strong> {mistake.reason}
						{mistake.refutation.length > 0 && (
							<>
								{" "}
								Reply:{" "}
								<strong>
									{mistake.refutation.map((move) => move.san).join(" ")}
								</strong>
								.
							</>
						)}
					</p>
					<ProvenanceBadge provenance={mistake.provenance} />
				</>
			)}
			{by_user && (
				<p>
					{moveCost(reviewed)}
					{engine && (
						<>
							{" "}
							Engine: {mover ? "this move" : "your move"}{" "}
							<strong>{formatScore(engine.move_score_cp, engine.move_mate)}</strong>
							{engine.best_move.uci !== reviewed.move.uci && (
								<>
									, best {engine.best_move.san}{" "}
									<strong>
										{formatScore(engine.best_score_cp, engine.best_mate)}
									</strong>
								</>
							)}{" "}
							from {mover ? `${mover}'s` : "your"} side.
						</>
					)}
				</p>
			)}
			{others.length > 0 && <TheoryMoves moves={others} known={theory !== null} />}
		</article>
	);
}

/** The first moves are in most courses, and nobody needs twenty links. */
const SHOWN_COURSE_LINKS = 3;

function InTheory({ theory }: { theory: TheoryMove }) {
	const hidden = theory.courses.length - SHOWN_COURSE_LINKS;
	return (
		<p>
			{theory.courses.length > 0 ? (
				<>
					In your courses:{" "}
					{theory.courses.slice(0, SHOWN_COURSE_LINKS).map((course) => (
						<CourseLink key={course.id} {...course} />
					))}
					{hidden > 0 && ` and ${String(hidden)} more`}
				</>
			) : (
				<>
					Known opening: <strong>{theory.opening}</strong>.
				</>
			)}
		</p>
	);
}

function TheoryMoves({ moves, known }: { moves: readonly TheoryMove[]; known: boolean }) {
	return (
		<div>
			<p>{known ? "Theory also plays:" : "Theory plays:"}</p>
			<ul className="theory-moves">
				{moves.map((known) => (
					<li key={known.move.uci}>
						<strong>{known.move.san}</strong>{" "}
						<span className="muted">{playedBy(known)}</span>
					</li>
				))}
			</ul>
		</div>
	);
}
