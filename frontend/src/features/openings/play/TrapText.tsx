import type { TrapInfo } from "../api";
import { ExplainedText } from "../trainer/ExplainedText";

const PERCENT = 100;

/** What a trap is about, how to answer it, and how many people fall for it. */
export function TrapText({ trap }: { trap: TrapInfo }) {
	return (
		<>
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
		</>
	);
}
