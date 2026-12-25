import { formatScore, type TopLine, useTopLines } from "../../../shared/board/evaluation";
import { numberMoves } from "../../../shared/board/notation";
import type { MoveOut } from "../api";

function scoreLabel(line: TopLine): string {
	return `Evaluation ${formatScore(line.score_cp, line.mate)} from White's point of view`;
}

interface EngineLinesProps {
	fen: string;
	/** Do not ask the engine yet. */
	paused?: boolean;
	/** When set, each move is a button that plays the line up to it. */
	onPlay?: (moves: readonly MoveOut[]) => void;
}

/** One line with numbered moves, each a button. */
function PlayableLine({
	moves,
	fen,
	onPlay,
}: {
	moves: readonly MoveOut[];
	fen: string;
	onPlay: (moves: readonly MoveOut[]) => void;
}) {
	const names = numberMoves(
		moves.map((move) => move.san),
		fen,
	).split(" ");
	return names.map((name, index) => (
		<button
			// A move can come twice in a line, but not at the same place.
			key={`${String(index)}:${name}`}
			type="button"
			className="move-button"
			onClick={() => {
				onPlay(moves.slice(0, index + 1));
			}}
		>
			{name}
		</button>
	));
}

function Body({ fen, paused = false, onPlay }: EngineLinesProps) {
	const query = useTopLines(fen, !paused);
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
				{data.depth !== null && `, depth ${String(data.depth)}`}. Engine analysis of this
				position, not opening theory. Scores are from White&apos;s point of view.
			</p>
			<ol className="engine-lines__list">
				{data.lines.map((line) => (
					<li key={line.moves[0]?.uci ?? ""} className="engine-lines__item">
						<span className="engine-lines__score" aria-label={scoreLabel(line)}>
							{formatScore(line.score_cp, line.mate)}
						</span>
						<span className="engine-lines__moves">
							{onPlay ? (
								<PlayableLine moves={line.moves} fen={fen} onPlay={onPlay} />
							) : (
								numberMoves(
									line.moves.map((move) => move.san),
									fen,
								)
							)}
						</span>
					</li>
				))}
			</ol>
		</>
	);
}

/** The engine's three best continuations from a position. */
export function EngineLines(props: EngineLinesProps) {
	return (
		<article className="explain-card engine-lines" aria-labelledby="engine-lines-title">
			<h3 id="engine-lines-title" className="explain-card__title">
				Engine&apos;s top continuations
			</h3>
			<Body {...props} />
		</article>
	);
}
