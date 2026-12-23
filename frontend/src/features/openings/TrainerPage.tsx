import { Link, useParams, useSearchParams } from "react-router";

import { type BoardArrow, ChessBoard } from "../../shared/board/ChessBoard";
import { squaresOf } from "../../shared/board/chess";
import { MoveInput } from "../../shared/board/MoveInput";
import { QueryState } from "../../shared/ui/QueryState";
import { type CourseDetail, type LineDetail, useCourse, useLine } from "./api";
import { ExplainedText } from "./trainer/ExplainedText";
import { FeedbackPanel } from "./trainer/FeedbackPanel";
import { LineComplete } from "./trainer/LineComplete";
import { MoveList } from "./trainer/MoveList";
import type { TrainerState } from "./trainer/trainerState";
import { useTrainer } from "./trainer/useTrainer";
import { MODE_LABELS, parseTrainingMode, TRAINING_MODES, type TrainingMode } from "./trainingMode";

export function TrainerPage() {
	const { courseId = "", lineId } = useParams();
	const [searchParams] = useSearchParams();
	const mode = parseTrainingMode(searchParams.get("mode"));
	const course = useCourse(courseId);
	const resolvedLineId = lineId ?? course.data?.main_line_id;
	const line = useLine(courseId, resolvedLineId);

	return (
		<section className="page trainer-page" aria-labelledby="page-title">
			<h1 id="page-title" className="visually-hidden">
				Trainer: {MODE_LABELS[mode]}
			</h1>
			<QueryState query={course} what="course">
				{(courseData) => (
					<QueryState query={line} what="line">
						{(lineData) => (
							// A new line or mode starts a fresh attempt.
							<TrainerSession
								key={`${lineData.id}:${mode}`}
								course={courseData}
								line={lineData}
								mode={mode}
							/>
						)}
					</QueryState>
				)}
			</QueryState>
		</section>
	);
}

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

function TrainerSession({ course, line: startLine, mode }: TrainerSessionProps) {
	const trainer = useTrainer(course.id, mode, startLine);
	const { state, fen } = trainer;
	// After "Continue there" the trainer follows a different line than the one in the URL.
	const currentLineQuery = useLine(course.id, state.lineId);
	const line = currentLineQuery.data ?? startLine;
	const expectedMove = line.moves[state.linePly];
	const yourTurn = state.status === "your-turn";

	const arrows: BoardArrow[] = [];
	const marks: Record<string, "last-move" | "hint"> = {};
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

	const latestNote = state.notes.at(-1);
	const sideName = line.side === "white" ? "White" : "Black";

	return (
		<div className="trainer">
			<div className="trainer__board">
				<ChessBoard
					fen={fen}
					orientation={line.side}
					canMove={yourTurn}
					onMove={trainer.play}
					arrows={arrows}
					marks={marks}
					label={`Chess board. You play ${sideName}. ${statusText(state)}${
						lastMove ? ` Last move: ${lastMove.san}.` : ""
					}`}
				/>
				<MoveInput fen={fen} disabled={!yourTurn} onMove={trainer.play} />
			</div>

			<div className="trainer__panel">
				<p className="trainer__course">
					<Link to={`/openings/${course.id}`}>{course.name}</Link>
				</p>
				<h2 className="trainer__line">{line.name}</h2>
				<ModeSwitch courseId={course.id} lineId={startLine.id} mode={mode} />

				<p className="trainer__status" role="status">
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
						mode={mode}
						mistakes={state.mistakes}
						hintsUsed={state.hintsUsed}
						failed={state.failed}
						onReplay={trainer.restart}
					/>
				) : (
					<>
						{mode === "learn" && yourTurn && expectedMove && (
							<p className="trainer__expected">
								Play <strong>{expectedMove.san}</strong> (shown by the arrow).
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
									Note on {latestNote.ply % 2 === 1 ? "White's" : "Black's"} move
								</h3>
								<ExplainedText
									text={latestNote.text}
									provenance={latestNote.provenance}
								/>
							</div>
						)}
						<p className="trainer__mistakes">
							Mistakes: {state.mistakes}
							{state.hintsUsed > 0 && ` · Hints: ${String(state.hintsUsed)}`}
						</p>
					</>
				)}

				<h3>Moves</h3>
				<MoveList moves={state.moves} pending={state.pendingMove} />
			</div>
		</div>
	);
}

interface ModeSwitchProps {
	courseId: string;
	lineId: string;
	mode: TrainingMode;
}

function ModeSwitch({ courseId, lineId, mode }: ModeSwitchProps) {
	return (
		<nav className="mode-switch" aria-label="Training mode">
			{TRAINING_MODES.map((option) => (
				<Link
					key={option}
					to={`/openings/${courseId}/train/${lineId}?mode=${option}`}
					className="mode-switch__link"
					aria-current={option === mode ? "page" : undefined}
				>
					{MODE_LABELS[option]}
				</Link>
			))}
		</nav>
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
			The move is <strong>{expectedSan}</strong> (shown by the arrow). This attempt now counts
			as not yet learned.
		</p>
	);
}
