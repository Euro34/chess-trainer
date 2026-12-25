import { plyInWords } from "../sideLabel";
import type { PlayReview, ReviewedMove, SurpriseOut, TheoryMove } from "../api";
import { CourseLink } from "../CourseLink";
import { EngineLines } from "../trainer/EngineLines";
import { ExplainedText, ProvenanceBadge } from "../trainer/ExplainedText";
import { formatScore } from "../trainer/feedback";
import { MoveList } from "../trainer/MoveList";
import { BlockReply } from "./BlockReply";
import type { Game } from "./playSetup";
import { pawns } from "./playText";
import { countVerdicts, moveCost, reviewMarks, VERDICTS } from "./reviewText";

const PERCENT = 100;

interface MoveReviewProps {
	review: PlayReview;
	side: Game["side"];
	/** The position after `ply` moves; `ply` is the one on the board. */
	fen: string;
	ply: number;
	onSelect: (ply: number) => void;
	/** Where the game stopped at a mistake (training only). */
	stops: readonly number[];
}

/** Every move of the finished game: theory first, then the engine. */
export function MoveReview({ review, side, fen, ply, onSelect, stops }: MoveReviewProps) {
	const { moves, surprise } = review;
	const selected = moves[ply - 1];
	const weak = moves.filter(({ verdict }) => verdict === "mistake" || verdict === "inaccuracy");
	return (
		<section className="review" aria-labelledby="review-title">
			<h3 id="review-title" className="review__title">
				Your moves
			</h3>
			<p className="chip-row">
				{countVerdicts(moves).map(([verdict, count]) => (
					<span key={verdict} className="chip">
						<span
							className={`move-mark move-mark--${VERDICTS[verdict].tone}`}
							aria-hidden="true"
						>
							{VERDICTS[verdict].symbol}
						</span>{" "}
						{VERDICTS[verdict].label} <strong>{count}</strong>
					</span>
				))}
			</p>
			{weak.length > 0 && (
				<p className="button-row">
					{weak.map((move) => (
						<button
							key={move.ply}
							type="button"
							className="button button--small"
							onClick={() => {
								onSelect(move.ply);
							}}
						>
							{move.verdict === "mistake" ? "Mistake" : "Inaccuracy"}:{" "}
							{moveName(move)}
						</button>
					))}
				</p>
			)}
			{surprise && <Surprise surprise={surprise} stops={stops} onSelect={onSelect} />}
			<MoveList
				moves={moves.map(({ move }) => move)}
				pending={null}
				marks={reviewMarks(moves)}
				onSelect={onSelect}
				currentPly={ply}
			/>
			<div aria-live="polite">
				{selected ? (
					<MoveDetail reviewed={selected} />
				) : (
					<p className="muted">The starting position.</p>
				)}
			</div>
			{selected && !selected.by_user && (
				<BlockReply
					key={selected.ply}
					side={side}
					before={moves.slice(0, ply - 1).map(({ move }) => move)}
					reply={selected.move}
				/>
			)}
			<EngineLines fen={fen} />
		</section>
	);
}

/** "3. Bc4" or "3... Nf6". */
function moveName({ ply, move }: ReviewedMove): string {
	const dots = ply % 2 === 1 ? "." : "...";
	return `${String(Math.ceil(ply / 2))}${dots} ${move.san}`;
}

function MoveDetail({ reviewed }: { reviewed: ReviewedMove }) {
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
								Answer:{" "}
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
							Engine: your move{" "}
							<strong>{formatScore(engine.move_score_cp, engine.move_mate)}</strong>
							{engine.best_move.uci !== reviewed.move.uci && (
								<>
									, best {engine.best_move.san}{" "}
									<strong>
										{formatScore(engine.best_score_cp, engine.best_mate)}
									</strong>
								</>
							)}{" "}
							from your side.
						</>
					)}
				</p>
			)}
			{others.length > 0 && <TheoryMoves moves={others} known={theory !== null} />}
		</article>
	);
}

function InTheory({ theory }: { theory: TheoryMove }) {
	return (
		<p>
			{theory.courses.length > 0 ? (
				<>
					In your courses:{" "}
					{theory.courses.map((course) => (
						<CourseLink key={course.id} {...course} />
					))}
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
				{moves.map(({ move, courses, opening }) => (
					<li key={move.uci}>
						<strong>{move.san}</strong>{" "}
						<span className="muted">
							{courses.length > 0
								? courses.map((course) => course.name).join(", ")
								: opening}
						</span>
					</li>
				))}
			</ul>
		</div>
	);
}

interface SurpriseProps {
	surprise: SurpriseOut;
	stops: readonly number[];
	onSelect: (ply: number) => void;
}

/** The trap or the blunder the bot had in store, told only now. */
function Surprise({ surprise, stops, onSelect }: SurpriseProps) {
	const { trap, move, ply, loss_cp: loss } = surprise;
	const show = (
		<button
			type="button"
			className="button button--small"
			onClick={() => {
				onSelect(ply);
			}}
		>
			Show on the board
		</button>
	);
	if (!trap) {
		return (
			<article className="explain-card">
				<h4 className="explain-card__title">Your opponent blundered</h4>
				<p>
					<strong>{move.san}</strong> ({plyInWords(ply)}) was a mistake on purpose
					{loss !== null && `: it gives away about ${pawns(loss)} pawns`}. Did you punish
					it?
				</p>
				{show}
			</article>
		);
	}
	const outcome = trap.fell_for_it
		? "You fell for it."
		: stops.includes(ply + 1)
			? "You took a losing answer back."
			: "You did not fall for it.";
	return (
		<article className="explain-card">
			<h4 className="explain-card__title">A trap: {trap.name}</h4>
			<p>
				Your opponent set it with <strong>{move.san}</strong> ({plyInWords(ply)}).{" "}
				<strong>{outcome}</strong>
			</p>
			<ExplainedText {...trap.idea} />
			<p>
				A good answer is <strong>{trap.answer_move.san}</strong>.
			</p>
			<ExplainedText {...trap.answer} />
			<p className="muted">
				{Math.round(trap.fall_share * PERCENT)}% of players {trap.players} fall for it (
				<a href={trap.source_url} target="_blank" rel="noreferrer">
					{trap.games.toLocaleString("en")} games
					<span className="visually-hidden"> (opens in a new tab)</span>
				</a>
				, counted {trap.retrieved_at}).
			</p>
			{show}
		</article>
	);
}
