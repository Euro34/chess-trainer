import { useMutation } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { useSearchParams } from "react-router";

import { type BoardArrow, type BoardMark, ChessBoard } from "../../shared/board/ChessBoard";
import { squaresOf } from "../../shared/board/chess";
import { EvalBar } from "../../shared/board/EvalBar";
import { MoveInput } from "../../shared/board/MoveInput";
import { animationMs, useUserSettings } from "../../shared/settings/settings";
import { SoundToggle } from "../../shared/settings/SoundToggle";
import { BackLink } from "../../shared/ui/BackLink";
import { useReducedMotion } from "../../shared/ui/useReducedMotion";
import { gradePlay } from "./api";
import { CourseLink } from "./CourseLink";
import { HintPanel } from "./play/HintPanel";
import { MistakeCard } from "./play/MistakeCard";
import { type PlayAnswers, PlayQuestions } from "./play/PlayQuestions";
import { PlayResult } from "./play/PlayResult";
import { type Game, newGame, parseSetup } from "./play/playSetup";
import { type PlayState, shownCosts, shownMoves } from "./play/playState";
import { usePlay } from "./play/usePlay";
import { SideChip } from "./SideChip";
import { SIDE_NAMES } from "./sideLabel";
import { MoveList } from "./trainer/MoveList";
import { useAttemptRecording } from "./trainer/useAttemptRecording";
import { useTrainerSounds } from "./trainer/useTrainerSounds";

/** Play against a bot that knows the courses. The setup comes from the Openings page. */
export function RandomPlayPage() {
	const [params] = useSearchParams();
	const setup = parseSetup(params);
	const [game, setGame] = useState(() => newGame(setup));
	const title = useRef<HTMLHeadingElement>(null);
	const startNext = () => {
		setGame(newGame(setup));
		// The pressed button goes away with the old game; keep the keyboard on this page.
		title.current?.focus();
	};
	return (
		<section className="page trainer-page" aria-labelledby="page-title">
			<h1 id="page-title" ref={title} tabIndex={-1} className="visually-hidden">
				Random opening
			</h1>
			<PlayGame key={game.seed} game={game} onPlayAgain={startNext} />
		</section>
	);
}

function statusText(state: PlayState): string {
	switch (state.status) {
		case "starting":
		case "opponent":
			return "The opponent is moving…";
		case "your-turn":
			return "Your move.";
		case "judging":
			return "Checking your move…";
		case "feedback":
			return "Take the move back, or play it anyway.";
		case "finished":
			return "The opening is over.";
		case "error":
			return state.error ?? "Something went wrong.";
	}
}

interface PlayGameProps {
	game: Game;
	onPlayAgain: () => void;
}

function PlayGame({ game, onPlayAgain }: PlayGameProps) {
	const { state, fen, play, keepMove, askHint, hintStatus, dispatch } = usePlay(game);
	const settings = useUserSettings();
	const reducedMotion = useReducedMotion();
	const [answers, setAnswers] = useState<PlayAnswers | null>(null);
	const grade = useMutation({ mutationFn: gradePlay });
	const finishedLine = state.ending?.line;
	// Only a finished repertoire line is saved, with the mistakes made in it.
	const recording = useAttemptRecording(finishedLine?.course_id ?? "", "play", {
		attempt: 0,
		lineId: finishedLine?.line_id ?? "",
		status: finishedLine ? "complete" : "your-turn",
		mistakes: state.memory.mistakes,
		hintsUsed: state.memory.hints,
		failed: state.memory.failed,
	});
	const playPremoveSound = useTrainerSounds(
		{ ...state, status: state.status === "finished" ? "complete" : state.status },
		settings.sound,
	);

	const submitAnswers = (given: PlayAnswers) => {
		setAnswers(given);
		grade.mutate({ ...game, moves: state.moves.map((move) => move.uci), ...given });
	};

	const lastMove = shownMoves(state).at(-1);
	const marks: Record<string, BoardMark> = {};
	if (lastMove) {
		const { from, to } = squaresOf(lastMove.uci);
		marks[from] = "last-move";
		marks[to] = "last-move";
	}
	const yourTurn = state.status === "your-turn";
	const waiting = ["starting", "opponent", "judging"].includes(state.status);
	const arrows: BoardArrow[] = [];
	for (const { move } of yourTurn ? (state.hint?.moves ?? []) : []) {
		const { from, to } = squaresOf(move.uci);
		marks[from] = "hint";
		if (state.hintMovesShown) {
			arrows.push({ from, to, kind: "hint" });
		}
	}
	const takeBack = () => {
		dispatch({ type: "take-back" });
	};

	return (
		<div className="trainer trainer--game">
			<div className="trainer__board">
				<div className="board-with-bar">
					{grade.data ? <EvalBar fen={fen} orientation={game.side} /> : <HiddenEvalBar />}
					<ChessBoard
						fen={fen}
						orientation={game.side}
						canMove={yourTurn}
						onMove={play}
						canPremove={waiting}
						onPremoveSet={playPremoveSound}
						allowDrawing
						marks={marks}
						arrows={arrows}
						animationMs={animationMs(settings.animation_speed, reducedMotion)}
						label={`Chess board. You play ${SIDE_NAMES[game.side]}. ${statusText(state)}${
							lastMove ? ` Last move: ${lastMove.san}.` : ""
						}`}
					/>
				</div>
				<div className="board-tools">
					<MoveInput fen={fen} disabled={!yourTurn} onMove={play} />
					<SoundToggle />
				</div>
			</div>

			<div className="trainer__panel">
				<div className="game-bar">
					<BackLink to="/openings">Openings</BackLink>
					<button type="button" className="button button--small" onClick={onPlayAgain}>
						<span aria-hidden="true">↻</span> New random opening
					</button>
				</div>
				{!grade.data && <CurrentOpening state={state} side={game.side} />}
				<p className={`trainer__status trainer__status--${state.status}`} role="status">
					{statusText(state)}
				</p>
				{state.status === "error" && state.pendingMove && (
					<div className="button-row">
						<button type="button" className="button" onClick={takeBack}>
							Take back
						</button>
					</div>
				)}
				{state.status === "feedback" && state.feedback && (
					<MistakeCard
						response={state.feedback}
						moveShown={state.moveShown}
						previewShown={state.previewMoves.length > 0}
						onShowPreview={() => {
							dispatch({ type: "show-preview" });
						}}
					>
						<button type="button" className="button button--primary" onClick={takeBack}>
							Take back
						</button>
						<button type="button" className="button" onClick={keepMove}>
							Play it anyway
						</button>
						{!state.moveShown && (
							<button
								type="button"
								className="button"
								onClick={() => {
									dispatch({ type: "show-move" });
								}}
							>
								Show the move
							</button>
						)}
					</MistakeCard>
				)}
				{state.ending && !grade.data && (
					<PlayQuestions
						quiz={state.ending.quiz}
						checking={grade.isPending}
						onSubmit={submitAnswers}
					/>
				)}
				{grade.isError && (
					<p className="save-status save-status--error" role="alert">
						Your answers could not be checked. Please try again.
					</p>
				)}
				{state.ending && grade.data && answers && (
					<PlayResult
						state={state}
						ending={state.ending}
						fen={fen}
						answers={answers}
						grade={grade.data}
						recording={recording}
						onPlayAgain={onPlayAgain}
					/>
				)}
				<div className="game-moves">
					<h2 className="trainer__moves-title">Moves</h2>
					<MoveList
						moves={state.moves}
						pending={state.pendingMove}
						costs={shownCosts(state, grade.isSuccess)}
					/>
				</div>
				{!state.ending && (
					<HintPanel
						hint={yourTurn ? state.hint : null}
						movesShown={state.hintMovesShown}
						status={hintStatus}
						disabled={!yourTurn}
						onAsk={askHint}
						onShowMoves={() => {
							dispatch({ type: "show-hint-moves" });
						}}
					/>
				)}
			</div>
		</div>
	);
}

/** Keeps the place of the evaluation bar: its value would answer the first question. */
function HiddenEvalBar() {
	const text = "The evaluation is shown after the questions";
	return (
		<div className="eval-bar eval-bar--off" role="img" aria-label={text} title={text}>
			<span className="eval-bar__value eval-bar__value--bottom" aria-hidden="true">
				?
			</span>
		</div>
	);
}

/** What the moves so far are called. It says nothing about the moves to come. */
function CurrentOpening({ state, side }: { state: PlayState; side: Game["side"] }) {
	const { opening } = state;
	return (
		<div className="current-opening">
			<SideChip side={side} />
			<p className="current-opening__name" aria-live="polite">
				<span className="visually-hidden">Opening: </span>
				{opening?.name ?? (state.moves.length > 0 ? "No name yet" : "Start position")}
			</p>
			{opening?.course_id && (
				<CourseLink id={opening.course_id} name={opening.course_name ?? opening.name} />
			)}
		</div>
	);
}
