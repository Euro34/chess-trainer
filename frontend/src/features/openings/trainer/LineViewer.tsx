import { useEffect, useMemo, useState } from "react";

import {
	BoardReferenceContext,
	type BoardReferenceContextValue,
} from "../../../shared/board/boardReference";
import { type BoardArrow, type BoardMark, ChessBoard } from "../../../shared/board/ChessBoard";
import { replayUci, squaresOf } from "../../../shared/board/chess";
import { EvalBar } from "../../../shared/board/EvalBar";
import type { BoardReference } from "../../../shared/board/notation";
import { BackLink } from "../../../shared/ui/BackLink";
import type { CourseDetail, LineDetail } from "../api";
import { ExplainedText } from "./ExplainedText";
import { LineExplanation } from "./LineComplete";
import { ModeSwitch } from "./ModeSwitch";
import { MoveList } from "./MoveList";

interface LineViewerProps {
	course: CourseDetail;
	line: LineDetail;
}

/** Keys that move through the line, unless the user is typing somewhere. */
function isTyping(target: EventTarget | null): boolean {
	return (
		target instanceof HTMLElement &&
		(target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))
	);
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
	const [ply, setPly] = useState(total);
	const goTo = (next: number) => {
		setPly(Math.max(0, Math.min(total, next)));
	};
	const fen = useMemo(
		() => replayUci(line.moves.slice(0, ply).map((move) => move.uci)).fen(),
		[line, ply],
	);

	useEffect(() => {
		const keys: Record<string, (current: number) => number> = {
			ArrowLeft: (current) => current - 1,
			ArrowRight: (current) => current + 1,
			Home: () => 0,
			End: () => total,
		};
		const onKeyDown = (event: KeyboardEvent) => {
			const step = keys[event.key];
			if (!step || isTyping(event.target) || event.altKey || event.ctrlKey || event.metaKey) {
				return;
			}
			event.preventDefault();
			setPly((current) => Math.max(0, Math.min(total, step(current))));
		};
		window.addEventListener("keydown", onKeyDown);
		return () => {
			window.removeEventListener("keydown", onKeyDown);
		};
	}, [total]);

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
					<div
						className="viewer-controls"
						role="group"
						aria-label="Step through the line"
					>
						<button
							type="button"
							className="button"
							onClick={() => {
								goTo(0);
							}}
							disabled={ply === 0}
							aria-label="Go to the start"
						>
							<span aria-hidden="true">⏮</span>
						</button>
						<button
							type="button"
							className="button"
							onClick={() => {
								goTo(ply - 1);
							}}
							disabled={ply === 0}
							aria-label="Previous move"
						>
							<span aria-hidden="true">◀</span>
						</button>
						<span className="viewer-controls__position">
							{String(ply)} / {String(total)}
						</span>
						<button
							type="button"
							className="button"
							onClick={() => {
								goTo(ply + 1);
							}}
							disabled={atEnd}
							aria-label="Next move"
						>
							<span aria-hidden="true">▶</span>
						</button>
						<button
							type="button"
							className="button"
							onClick={() => {
								goTo(total);
							}}
							disabled={atEnd}
							aria-label="Go to the end"
						>
							<span aria-hidden="true">⏭</span>
						</button>
					</div>
					<p className="muted viewer-controls__hint">
						Keys: ← and → step through the moves, Home and End jump.
					</p>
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
						<LineExplanation line={line} fen={fen} />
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
