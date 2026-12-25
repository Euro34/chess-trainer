import { formatScore, type TopLine, useTopLines } from "../../../shared/board/evaluation";
import { numberMoves } from "../../../shared/board/notation";

function scoreLabel(line: TopLine): string {
	return `Evaluation ${formatScore(line.score_cp, line.mate)} from White's point of view`;
}

function Body({ fen }: { fen: string }) {
	const query = useTopLines(fen);
	if (query.isPending) {
		return (
			<p className="engine-lines__meta" role="status">
				The engine is analysing this position…
			</p>
		);
	}
	const data = query.data;
	if (query.isError || !data?.available) {
		return <p className="engine-lines__meta">The engine is not available right now.</p>;
	}
	if (data.outcome !== null || data.lines.length === 0) {
		return <p className="engine-lines__meta">The game is over in this position.</p>;
	}
	return (
		<>
			<p className="engine-lines__meta">
				{data.engine_name ?? "Engine"}
				{data.depth !== null && `, depth ${String(data.depth)}`}. Engine analysis of the
				final position, not opening theory. Scores are from White&apos;s point of view.
			</p>
			<ol className="engine-lines__list">
				{data.lines.map((line) => (
					<li key={line.moves[0]?.uci ?? ""} className="engine-lines__item">
						<span className="engine-lines__score" aria-label={scoreLabel(line)}>
							{formatScore(line.score_cp, line.mate)}
						</span>
						<span className="engine-lines__moves">
							{numberMoves(
								line.moves.map((move) => move.san),
								fen,
							)}
						</span>
					</li>
				))}
			</ol>
		</>
	);
}

/** The engine's three best continuations from where the line ends. */
export function EngineLines({ fen }: { fen: string }) {
	return (
		<article className="explain-card engine-lines" aria-labelledby="engine-lines-title">
			<h3 id="engine-lines-title" className="explain-card__title">
				Engine&apos;s top continuations
			</h3>
			<Body fen={fen} />
		</article>
	);
}
