import { useMemo, useState } from "react";
import { useParams, useSearchParams } from "react-router";

import {
	BoardReferenceContext,
	type BoardReferenceContextValue,
} from "../../shared/board/boardReference";
import { type BoardArrow, type BoardMark, ChessBoard } from "../../shared/board/ChessBoard";
import { squaresOf } from "../../shared/board/chess";
import { EvalBar } from "../../shared/board/EvalBar";
import { MoveInput } from "../../shared/board/MoveInput";
import type { BoardReference, MoveSequence } from "../../shared/board/notation";
import { RichText } from "../../shared/board/RichText";
import { animationMs, useUserSettings } from "../../shared/settings/settings";
import { SoundToggle } from "../../shared/settings/SoundToggle";
import { BackLink } from "../../shared/ui/BackLink";
import { QueryState } from "../../shared/ui/QueryState";
import { useReducedMotion } from "../../shared/ui/useReducedMotion";
import { AnalyseButton } from "./analysis/AnalyseButton";
import { AnalysisBoard } from "./analysis/AnalysisBoard";
import { useAnalysis } from "./analysis/useAnalysis";
import { type CourseDetail, type LineDetail, type MoveOut, useCourse, useLine } from "./api";
import { ExplainedText } from "./trainer/ExplainedText";
import { FeedbackPanel } from "./trainer/FeedbackPanel";
import { LineComplete } from "./trainer/LineComplete";
import { MoveList } from "./trainer/MoveList";
import type { TrainerState } from "./trainer/trainerState";
import { useAttemptRecording } from "./trainer/useAttemptRecording";
import { useTrainer } from "./trainer/useTrainer";
import { useTrainerSounds } from "./trainer/useTrainerSounds";
import { SIDE_NAMES } from "./sideLabel";
import { LineViewer } from "./trainer/LineViewer";
import { ModeSwitch } from "./trainer/ModeSwitch";
import { MODE_LABELS, parsePageMode, type TrainingMode } from "./trainingMode";

export function TrainerPage() {
	const { courseId = "", lineId } = useParams();
	const [searchParams] = useSearchParams();
	const mode = parsePageMode(searchParams.get("mode"));
	const course = useCourse(courseId);
	const resolvedLineId = lineId ?? course.data?.main_line_id;
	const line = useLine(courseId, resolvedLineId);

	return (
		<section className="page trainer-page" aria-labelledby="page-title">
			<h1 id="page-title" className="visually-hidden">
				{mode === "view" ? "View line" : `Trainer: ${MODE_LABELS[mode]}`}
			</h1>
			<QueryState query={course} what="course">
				{(courseData) => (
					<QueryState query={line} what="line">
						{(lineData) =>
							mode === "view" ? (
								<LineViewer key={lineData.id} course={courseData} line={lineData} />
							) : (
								// A new line or mode starts a fresh attempt.
								<TrainerSession
									key={`${lineData.id}:${mode}`}
									course={courseData}
									line={lineData}
									mode={mode}
								/>
							)
						}
					</QueryState>
				)}
			</QueryState>
		</section>
	);
}

const ANALYSIS_COST =
	"The analysis shows what to play. This attempt will count as not yet learned.";

interface TrainerSessionProps {
	course: CourseDetail;
	line: LineDetail;
	mode: TrainingMode;
}

function statusText(state: TrainerState): string {
	switch (state.status) {
		case "starting":
		case "opponent":
			return "The opponent is moving…";
		case "your-turn":
			return "Your move.";
		case "judging":
			return "Checking your move…";
		case "feedback":
			return "Choose what to do next.";
		case "complete":
			return "Line complete.";
		case "error":
			return state.error ?? "Something went wrong.";
	}
}

/**
 * The moves that notation in the panel can refer to, most specific first: the move being judged
 * and the line's move at the same point, then what follows them, then the game so far.
 */
function referenceSequences(state: TrainerState, line: LineDetail): MoveSequence[] {
	const ply = state.moves.length + 1;
	const feedback = state.feedback;
	const expected = feedback?.expected_move ?? line.moves[state.linePly];
	const one = (move: MoveOut | null | undefined) => (move ? [move] : []);
	return [
		{ startPly: ply, moves: one(state.pendingMove) },
		{ startPly: ply, moves: one(expected) },
		{ startPly: ply, moves: one(feedback?.engine?.best_move) },
		{ startPly: ply + 1, moves: feedback?.mistake?.refutation ?? [] },
		{ startPly: ply + 1, moves: one(feedback?.engine?.reply) },
		{ startPly: 1, moves: state.moves },
		{ startPly: 1, moves: line.moves },
	];
}

/** One training session on a board: a line (Learn, Practice, Review) or the whole course (mixed). */
export function TrainerSession({ course, line: startLine, mode }: TrainerSessionProps) {
	const trainer = useTrainer(course.id, mode, startLine);
	const analysis = useAnalysis();
	const { state, fen } = trainer;
	const settings = useUserSettings();
	const reducedMotion = useReducedMotion();
	const recording = useAttemptRecording(course.id, mode, state);
	const playPremoveSound = useTrainerSounds(state, settings.sound);
	// After "Continue there" the trainer follows a different line than the one in the URL.
	const currentLineQuery = useLine(course.id, state.lineId);
	const line = currentLineQuery.data ?? startLine;
	const expectedMove = line.moves[state.linePly];
	const yourTurn = state.status === "your-turn";

	// A reference belongs to the position it was shown on; a new position clears it.
	const [reference, setReference] = useState<{ fen: string; ref: BoardReference } | null>(null);
	const shownReference = reference?.fen === fen ? reference.ref : null;
	const boardContext = useMemo<BoardReferenceContextValue>(
		() => ({
			sequences: referenceSequences(state, line),
			fen,
			show: (ref) => {
				setReference(ref ? { fen, ref } : null);
			},
		}),
		[state, line, fen],
	);

	const arrows: BoardArrow[] = [];
	const marks: Record<string, BoardMark> = {};
	const lastMove = [...state.moves, ...(state.pendingMove ? [state.pendingMove] : [])].at(-1);
	if (lastMove) {
		const { from, to } = squaresOf(lastMove.uci);
		marks[from] = "last-move";
		marks[to] = "last-move";
	}
	if (yourTurn && expectedMove) {
		const { from, to } = squaresOf(expectedMove.uci);
		if (mode === "learn" || state.hintLevel === 2) {
			arrows.push({ from, to, kind: mode === "learn" ? "expected" : "hint" });
		} else if (state.hintLevel === 1) {
			marks[from] = "hint";
		}
	}

	if (shownReference) {
		marks[shownReference.to] = "reference";
		if (shownReference.from) {
			marks[shownReference.from] = "reference";
			arrows.push({ from: shownReference.from, to: shownReference.to, kind: "reference" });
		}
	}

	// Learn shows every move anyway; elsewhere the analysis gives away what is being tested.
	const costsLearned = mode !== "learn" && state.status !== "complete" && !state.failed;
	if (analysis.start) {
		return (
			<AnalysisBoard
				side={line.side}
				start={analysis.start}
				back={
					<button type="button" className="button" onClick={analysis.close}>
						<span aria-hidden="true">←</span> Back to training
					</button>
				}
			/>
		);
	}

	const latestNote = state.notes.at(-1);
	const sideName = SIDE_NAMES[line.side];

	return (
		<BoardReferenceContext value={boardContext}>
			<div className="trainer">
				<div className="trainer__board">
					<div className="board-with-bar">
						<EvalBar fen={fen} orientation={line.side} />
						<ChessBoard
							fen={fen}
							orientation={line.side}
							canMove={yourTurn}
							onMove={trainer.play}
							canPremove={["starting", "opponent", "judging"].includes(state.status)}
							onPremoveSet={playPremoveSound}
							allowDrawing
							arrows={arrows}
							marks={marks}
							animationMs={animationMs(settings.animation_speed, reducedMotion)}
							label={`Chess board. You play ${sideName}. ${statusText(state)}${
								lastMove ? ` Last move: ${lastMove.san}.` : ""
							}${shownReference ? ` Highlighted: ${shownReference.label}.` : ""}`}
						/>
					</div>
					<div className="board-tools">
						<MoveInput fen={fen} disabled={!yourTurn} onMove={trainer.play} />
						<SoundToggle />
					</div>
					<AnalyseButton
						cost={costsLearned ? ANALYSIS_COST : null}
						autoFocus={analysis.returned}
						onAnalyse={() => {
							if (costsLearned) {
								trainer.analysed();
							}
							const pending = state.pendingMove ? [state.pendingMove] : [];
							const moves = [...state.moves, ...pending];
							analysis.open({ moves, ply: moves.length });
						}}
					/>
				</div>

				<div className="trainer__panel">
					<BackLink to={`/openings/${course.id}`}>{course.name}</BackLink>
					<header className="trainer__header">
						{mode === "mixed" ? (
							<>
								<h2 className="trainer__line">Mixed practice</h2>
								{state.status !== "complete" && (
									<CandidateLines course={course} candidates={state.candidates} />
								)}
							</>
						) : (
							<>
								<h2 className="trainer__line">{line.name}</h2>
								{mode === "review" ? (
									<p className="chip-row">
										<span className="badge badge--review">Review</span>
										<span className="muted">
											No arrows; the result schedules the next review.
										</span>
									</p>
								) : (
									<ModeSwitch
										courseId={course.id}
										lineId={startLine.id}
										mode={mode}
									/>
								)}
							</>
						)}
					</header>

					<p className={`trainer__status trainer__status--${state.status}`} role="status">
						{statusText(state)}
					</p>

					{state.status === "error" && (
						<div className="button-row">
							<button type="button" className="button" onClick={trainer.takeBack}>
								Take back
							</button>
							<button type="button" className="button" onClick={trainer.restart}>
								Start again
							</button>
						</div>
					)}

					{state.status === "feedback" && state.feedback && (
						<FeedbackPanel
							feedback={state.feedback}
							previewShown={state.previewMoves.length > 0}
							onTakeBack={trainer.takeBack}
							onContinue={trainer.continueThere}
							onShowPreview={trainer.showPreview}
						/>
					)}

					{state.status === "complete" ? (
						<LineComplete
							course={course}
							line={line}
							fen={fen}
							mode={mode}
							mistakes={state.mistakes}
							hintsUsed={state.hintsUsed}
							failed={state.failed}
							recording={recording}
							onReplay={trainer.restart}
						/>
					) : (
						<>
							{mode === "learn" && yourTurn && expectedMove && (
								<p className="trainer__expected">
									Play <RichText text={expectedMove.san} />, shown by the green
									arrow.
								</p>
							)}
							{mode !== "learn" && yourTurn && (
								<HintButtons
									hintLevel={state.hintLevel}
									expectedSan={expectedMove?.san}
									onHint={trainer.hint}
								/>
							)}
							{latestNote && (
								<div className="trainer__note" aria-live="polite">
									<h3>
										Note on {latestNote.ply % 2 === 1 ? "White's" : "Black's"}{" "}
										move {Math.ceil(latestNote.ply / 2)}
									</h3>
									<ExplainedText
										text={latestNote.text}
										provenance={latestNote.provenance}
									/>
								</div>
							)}
							<p className="chip-row trainer__counts">
								<span className="chip">
									<strong>{state.mistakes}</strong> mistakes
								</span>
								{state.hintsUsed > 0 && (
									<span className="chip">
										<strong>{state.hintsUsed}</strong> hints
									</span>
								)}
							</p>
						</>
					)}

					<h3 className="trainer__moves-title">Moves</h3>
					<MoveList moves={state.moves} pending={state.pendingMove} />
				</div>
			</div>
		</BoardReferenceContext>
	);
}

interface CandidateLinesProps {
	course: CourseDetail;
	candidates: readonly string[];
}

/** Mixed practice: the lines that still fit the moves played, narrowing as the game goes on. */
function CandidateLines({ course, candidates }: CandidateLinesProps) {
	const names = course.lines.filter((item) => candidates.includes(item.id));
	if (names.length === 0) {
		return (
			<p className="muted">
				Any line of the course can come up: <strong>{course.lines.length}</strong> lines.
			</p>
		);
	}
	return (
		<div className="candidates">
			<p className="candidates__title">
				<strong>{names.length}</strong> possible {names.length === 1 ? "line" : "lines"}
			</p>
			<ul className="pill-list" aria-label="Possible lines">
				{names.map((item) => (
					<li key={item.id} className="pill pill--static">
						{item.name}
					</li>
				))}
			</ul>
		</div>
	);
}

interface HintButtonsProps {
	hintLevel: number;
	expectedSan: string | undefined;
	onHint: () => void;
}

function HintButtons({ hintLevel, expectedSan, onHint }: HintButtonsProps) {
	if (hintLevel === 0) {
		return (
			<div className="button-row">
				<button type="button" className="button" onClick={onHint}>
					Hint
				</button>
			</div>
		);
	}
	if (hintLevel === 1) {
		return (
			<div className="button-row">
				<p className="trainer__hint">Hint: the piece to move is marked on the board.</p>
				<button type="button" className="button" onClick={onHint}>
					Show the move
				</button>
			</div>
		);
	}
	return (
		<p className="trainer__hint">
			The move is <RichText text={expectedSan ?? ""} />, shown by the arrow. This attempt now
			counts as not yet learned.
		</p>
	);
}
