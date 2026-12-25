import { RichText } from "../../../shared/board/RichText";
import type { EngineOut, JudgeMoveResponse } from "../api";
import { formatScore } from "./feedback";

const CENTIPAWNS_PER_PAWN = 100;

interface ScoreBoxProps {
	label: string;
	move: string | null;
	score: string;
	emphasis?: boolean;
}

function ScoreBox({ label, move, score, emphasis = false }: ScoreBoxProps) {
	return (
		<div className={`score-box${emphasis ? " score-box--emphasis" : ""}`}>
			<span className="score-box__label">
				{label}
				{move && (
					<>
						{" "}
						<RichText text={move} />
					</>
				)}
			</span>
			<span className="score-box__value">{score}</span>
			<span className="score-box__unit">for you</span>
		</div>
	);
}

function LossChip({ engine }: { engine: EngineOut }) {
	if (engine.move_mate !== null || engine.best_mate !== null) {
		return null;
	}
	const pawns = (engine.loss_cp / CENTIPAWNS_PER_PAWN).toFixed(1);
	if (!engine.costly && pawns === "0.0") {
		return <span className="chip chip--ok">As good as the best move</span>;
	}
	return engine.costly ? (
		<span className="chip chip--bad">
			Costs <strong>{pawns}</strong> pawns
		</span>
	) : (
		<span className="chip chip--ok">
			Within <strong>{pawns}</strong> pawns of the best move
		</span>
	);
}

interface EngineVerdictProps {
	response: JudgeMoveResponse;
	engine: EngineOut;
}

/**
 * The engine's numbers after a move: where the position ended up and how it compares with the
 * best move. Scores are from the user's side.
 */
export function EngineVerdict({ response, engine }: EngineVerdictProps) {
	const played = formatScore(engine.move_score_cp, engine.move_mate);
	const best = formatScore(engine.best_score_cp, engine.best_mate);
	// A sound move into another opening is not compared; a costly one is a mistake.
	const opening = response.result === "other_opening" ? response.other_opening?.name : undefined;

	return (
		<div className="engine-verdict" aria-label="Engine evaluation">
			<div className="engine-verdict__scores">
				<ScoreBox
					label={opening ? `End of ${opening}` : "Your move"}
					move={opening ? null : response.move.san}
					score={played}
					emphasis
				/>
				{opening === undefined && (
					<ScoreBox label="Best" move={engine.best_move.san} score={best} />
				)}
			</div>
			<p className="engine-verdict__foot">
				<LossChip engine={engine} />
				<span className="muted">
					{engine.engine_name}, depth {engine.depth}
				</span>
			</p>
		</div>
	);
}
