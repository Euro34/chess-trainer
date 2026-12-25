import { useMemo, useState } from "react";

import {
	BoardReferenceContext,
	type BoardReferenceContextValue,
} from "../../../shared/board/boardReference";
import { type BoardArrow, type BoardMark, ChessBoard } from "../../../shared/board/ChessBoard";
import { replayUci, squaresOf } from "../../../shared/board/chess";
import { EvalBar } from "../../../shared/board/EvalBar";
import type { BoardReference } from "../../../shared/board/notation";
import { BackLink } from "../../../shared/ui/BackLink";
import { AnalyseButton } from "../analysis/AnalyseButton";
import { AnalysisBoard } from "../analysis/AnalysisBoard";
import { useAnalysis } from "../analysis/useAnalysis";
import type { CourseDetail, LineDetail } from "../api";
import { ExplainedText } from "./ExplainedText";
import { EngineLines } from "./EngineLines";
import { LineExplanation } from "./LineComplete";
import { ModeSwitch } from "./ModeSwitch";
import { MoveList } from "./MoveList";
import { StepControls } from "./StepControls";
import { useStepper } from "./useStepper";

interface LineViewerProps {
	course: CourseDetail;
	line: LineDetail;
}

function moveName(ply: number): string {
	return `${ply % 2 === 1 ? "White's" : "Black's"} move ${String(Math.ceil(ply / 2))}`;
}

/**
 * Look through a line without playing it: it opens at the end, with the explanation and the
 * engine's continuations, and the arrows or keys step through the moves. Nothing is recorded.
 */
export function LineViewer({ course, line }: LineViewerProps) {
	const total = line.moves.length;
	const analysis = useAnalysis();
	const { ply, goTo } = useStepper(total, !analysis.start);
	const fen = useMemo(
		() => replayUci(line.moves.slice(0, ply).map((move) => move.uci)).fen(),
		[line, ply],
	);

	const [reference, setReference] = useState<{ fen: string; ref: BoardReference } | null>(null);
	const shownReference = reference?.fen === fen ? reference.ref : null;
	const boardContext = useMemo<BoardReferenceContextValue>(
		() => ({
			sequences: [{ startPly: 1, moves: line.moves }],
			fen,
			show: (ref) => {
				setReference(ref ? { fen, ref } : null);
			},
		}),
		[line, fen],
	);

	const arrows: BoardArrow[] = [];
	const marks: Record<string, BoardMark> = {};
	const lastMove = ply > 0 ? line.moves[ply - 1] : undefined;
	if (lastMove) {
		const { from, to } = squaresOf(lastMove.uci);
		marks[from] = "last-move";
		marks[to] = "last-move";
	}
	if (shownReference) {
		marks[shownReference.to] = "reference";
		if (shownReference.from) {
			marks[shownReference.from] = "reference";
			arrows.push({ from: shownReference.from, to: shownReference.to, kind: "reference" });
		}
	}
	const note = line.notes.find((item) => item.ply === ply);
	const atEnd = ply === total;
	const position =
		ply === 0 ? "Start position" : `After ${moveName(ply)}: ${lastMove?.san ?? ""}`;

	if (analysis.start) {
		return (
			<AnalysisBoard
				side={line.side}
				start={analysis.start}
				back={
					<button type="button" className="button" onClick={analysis.close}>
						<span aria-hidden="true">←</span> Back to the line
					</button>
				}
			/>
		);
	}

	return (
		<BoardReferenceContext value={boardContext}>
			<div className="trainer">
				<div className="trainer__board">
					<div className="board-with-bar">
						<EvalBar fen={fen} orientation={line.side} />
						<ChessBoard
							fen={fen}
							orientation={line.side}
							canMove={false}
							onMove={() => undefined}
							allowDrawing
							arrows={arrows}
							marks={marks}
							animationMs={0}
							label={`Chess board, viewing ${line.name}. ${position}.`}
						/>
					</div>
					<StepControls
						ply={ply}
						total={total}
						goTo={goTo}
						label="Step through the line"
					/>
					<AnalyseButton
						cost={null}
						autoFocus={analysis.returned}
						onAnalyse={() => {
							analysis.open({ moves: line.moves, ply });
						}}
					/>
				</div>

				<div className="trainer__panel">
					<BackLink to={`/openings/${course.id}`}>{course.name}</BackLink>
					<header className="trainer__header">
						<h2 className="trainer__line">{line.name}</h2>
						<ModeSwitch courseId={course.id} lineId={line.id} mode="view" />
					</header>
					<p className="trainer__status" role="status">
						{position}.{atEnd ? " End of the line." : ""}
					</p>

					{note && (
						<div className="trainer__note">
							<h3>Note on {moveName(note.ply)}</h3>
							<ExplainedText text={note.text} provenance={note.provenance} />
						</div>
					)}
					{atEnd ? (
						<>
							<LineExplanation line={line} />
							<EngineLines fen={fen} />
						</>
					) : (
						<div className="button-row">
							<button
								type="button"
								className="button button--primary"
								onClick={() => {
									goTo(total);
								}}
							>
								Skip to the end <span aria-hidden="true">⏭</span>
							</button>
						</div>
					)}

					<h3 className="trainer__moves-title">Moves</h3>
					<MoveList moves={line.moves} pending={null} onSelect={goTo} currentPly={ply} />
				</div>
			</div>
		</BoardReferenceContext>
	);
}
