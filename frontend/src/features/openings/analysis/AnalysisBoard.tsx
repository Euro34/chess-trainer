import { type ReactNode, useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
	type BoardArrow,
	type BoardMark,
	type BoardSide,
	ChessBoard,
} from "../../../shared/board/ChessBoard";
import { replayUci, sanOfUci, sideToMove, squaresOf } from "../../../shared/board/chess";
import { ScoreBar } from "../../../shared/board/EvalBar";
import { scoreOf, useTopLines } from "../../../shared/board/evaluation";
import { MoveInput } from "../../../shared/board/MoveInput";
import { animationMs, useUserSettings } from "../../../shared/settings/settings";
import { QueryState } from "../../../shared/ui/QueryState";
import { useReducedMotion } from "../../../shared/ui/useReducedMotion";
import {
	type MoveOut,
	type PositionTheory,
	type TheoryMove,
	useMoveCheck,
	usePositionTheory,
} from "../api";
import { CourseLink, OpeningCourse } from "../CourseLink";
import { BlockedReplies } from "../play/BlockedReplies";
import { BlockReply } from "../play/BlockReply";
import { MoveDetail } from "../play/MoveDetail";
import { playedBy } from "../play/reviewText";
import { TrapText } from "../play/TrapText";
import { plyInWords, SIDE_NAMES } from "../sideLabel";
import { EngineLines } from "../trainer/EngineLines";
import { ExplainedText } from "../trainer/ExplainedText";
import { StepControls } from "../trainer/StepControls";
import { useStepKeys } from "../trainer/useStepper";
import {
	goToPly,
	inVariation,
	pathTo,
	playMove,
	playMoves,
	removeFrom,
	select,
	startTree,
} from "./moveTree";
import type { AnalysisStart } from "./useAnalysis";
import { useSettled } from "./useSettled";
import { VariationList } from "./VariationList";

interface AnalysisBoardProps {
	/** The user's side: at the bottom at first, and the side whose blocked replies are shown. */
	side: BoardSide;
	start: AnalysisStart;
	/** The way back: a button or a link. */
	back: ReactNode;
}

/**
 * Free analysis: both sides can be moved, variations are kept, and every position shows what
 * theory plays and what the engine thinks. Nothing here is judged as an answer or stored.
 */
export function AnalysisBoard({ side, start, back }: AnalysisBoardProps) {
	const [tree, setTree] = useState(() => startTree(start.moves, start.ply));
	const [orientation, setOrientation] = useState(side);
	const settings = useUserSettings();
	const reducedMotion = useReducedMotion();
	const heading = useRef<HTMLHeadingElement>(null);
	useEffect(() => {
		heading.current?.focus();
	}, []);

	const path = useMemo(() => pathTo(tree, tree.current), [tree]);
	const moves = path.map((node) => node.move);
	const ply = path.length;
	const total = pathTo(tree, tree.tip).length;
	const goTo = useCallback((next: number) => {
		setTree((current) => goToPly(current, next));
	}, []);
	useStepKeys(ply, total, goTo);

	const uciMoves = moves.map((move) => move.uci);
	const fen = replayUci(uciMoves).fen();
	const settled = useSettled(fen);
	const position = { side, moves: uciMoves };
	const theory = usePositionTheory(position);
	const check = useMoveCheck(position, settled);
	// The bar shows the best line's score, so that it always agrees with the lines listed.
	const lines = useTopLines(fen, settled);
	const best = lines.data?.lines[0]?.moves[0];

	const playLine = (line: readonly MoveOut[]) => {
		setTree((current) => playMoves(current, line));
	};
	const play = (uci: string) => {
		const san = sanOfUci(fen, uci);
		if (san) {
			setTree((current) => playMove(current, { uci, san }));
		}
	};

	const lastMove = moves.at(-1);
	const marks: Record<string, BoardMark> = {};
	if (lastMove) {
		const { from, to } = squaresOf(lastMove.uci);
		marks[from] = "last-move";
		marks[to] = "last-move";
	}
	const arrows: BoardArrow[] = best ? [{ ...squaresOf(best.uci), kind: "hint" }] : [];
	const mover = ply % 2 === 1 ? "white" : "black";
	const place = lastMove ? `After ${plyInWords(ply)}: ${lastMove.san}` : "Start position";

	return (
		<div className="trainer">
			<div className="trainer__board">
				<div className="board-with-bar">
					<ScoreBar
						fen={fen}
						orientation={orientation}
						score={lines.data && scoreOf(lines.data)}
						failed={lines.isError}
					/>
					<ChessBoard
						fen={fen}
						orientation={orientation}
						playing={sideToMove(fen)}
						canMove
						onMove={play}
						allowDrawing
						arrows={arrows}
						marks={marks}
						animationMs={animationMs(settings.animation_speed, reducedMotion)}
						label={`Analysis board. ${place}.${best ? ` Best move: ${best.san}.` : ""}`}
					/>
				</div>
				<StepControls ply={ply} total={total} goTo={goTo} label="Step through the moves" />
				<div className="board-tools">
					<MoveInput fen={fen} disabled={false} onMove={play} />
					<button
						type="button"
						className="button"
						onClick={() => {
							setOrientation(orientation === "white" ? "black" : "white");
						}}
					>
						<span aria-hidden="true">⇅</span> Flip board
					</button>
				</div>
			</div>

			<div className="trainer__panel review">
				{back}
				<h2 ref={heading} tabIndex={-1} className="review__title">
					Analysis
				</h2>
				<p role="status">{place}.</p>
				<VariationList
					tree={tree}
					onSelect={(id) => {
						setTree(select(tree, id));
					}}
				/>
				{inVariation(tree, tree.current) && (
					<div className="button-row">
						<button
							type="button"
							className="button button--small"
							onClick={() => {
								setTree(removeFrom(tree, tree.current));
							}}
						>
							Remove from {lastMove?.san} on
						</button>
					</div>
				)}
				{lastMove && (
					<QueryState query={check} what="check of the move">
						{(reviewed) => <MoveDetail reviewed={reviewed} mover={SIDE_NAMES[mover]} />}
					</QueryState>
				)}
				<QueryState query={theory} what="theory">
					{(data) => <Theory theory={data} onPlay={playLine} />}
				</QueryState>
				<EngineLines fen={fen} paused={!settled} onPlay={playLine} />
				{lastMove && mover !== side && (
					<BlockReply
						key={tree.current}
						side={side}
						before={moves.slice(0, -1)}
						reply={lastMove}
					/>
				)}
				<BlockedReplies side={side} />
			</div>
		</div>
	);
}

interface TheoryProps {
	theory: PositionTheory;
	onPlay: (moves: readonly MoveOut[]) => void;
}

/** What is known about the position: its name, what courses say, traps, and the next moves. */
function Theory({ theory: { opening, moves, notes, trap }, onPlay }: TheoryProps) {
	return (
		<article className="explain-card move-detail" aria-labelledby="theory-title">
			<h3 id="theory-title" className="explain-card__title">
				Theory
			</h3>
			{opening && (
				<div>
					<p>
						Opening: <strong>{opening.name}</strong>
					</p>
					<OpeningCourse opening={opening} />
				</div>
			)}
			{trap && (
				<>
					<p>
						This is a trap: <strong>{trap.name}</strong>
					</p>
					<TrapText trap={trap} />
				</>
			)}
			{notes.map(({ course, note }) => (
				<div key={course.id}>
					<ExplainedText {...note} />
					<CourseLink {...course} />
				</div>
			))}
			{moves.length === 0 ? (
				<p>Neither your courses nor the opening table go on from here.</p>
			) : (
				<TheoryNext moves={moves} onPlay={onPlay} />
			)}
		</article>
	);
}

/** More are folded away: the start position alone has twenty theory moves. */
const SHOWN_THEORY_MOVES = 6;

function TheoryNext({
	moves,
	onPlay,
}: { moves: readonly TheoryMove[] } & Omit<TheoryProps, "theory">) {
	const list = (items: readonly TheoryMove[]) => (
		<ul className="theory-moves">
			{items.map((known) => (
				<li key={known.move.uci}>
					<button
						type="button"
						className="move-button"
						onClick={() => {
							onPlay([known.move]);
						}}
					>
						{known.move.san}
					</button>{" "}
					<span className="muted">{playedBy(known)}</span>
				</li>
			))}
		</ul>
	);
	const rest = moves.slice(SHOWN_THEORY_MOVES);
	return (
		<div>
			<p>Theory plays:</p>
			{list(moves.slice(0, SHOWN_THEORY_MOVES))}
			{rest.length > 0 && (
				<details>
					<summary>{rest.length} more</summary>
					{list(rest)}
				</details>
			)}
		</div>
	);
}
