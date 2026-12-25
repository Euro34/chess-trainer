import { plyInWords } from "../sideLabel";
import type { PlayReview, SurpriseOut } from "../api";
import { EngineLines } from "../trainer/EngineLines";
import { MoveList } from "../trainer/MoveList";
import { BlockReply } from "./BlockReply";
import { MoveDetail } from "./MoveDetail";
import type { Game } from "./playSetup";
import { pawns } from "./playText";
import { countVerdicts, reviewMarks, VERDICTS } from "./reviewText";
import { TrapText } from "./TrapText";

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
			<article className="explain-card move-detail">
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
		<article className="explain-card move-detail">
			<h4 className="explain-card__title">A trap: {trap.name}</h4>
			<p>
				Your opponent set it with <strong>{move.san}</strong> ({plyInWords(ply)}).{" "}
				<strong>{outcome}</strong>
			</p>
			<TrapText trap={trap} />
			{show}
		</article>
	);
}
