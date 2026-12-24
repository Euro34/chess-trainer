import { useMutation } from "@tanstack/react-query";
import { useState } from "react";

import { type BoardMark, ChessBoard, type BoardSide } from "../../shared/board/ChessBoard";
import { squaresOf } from "../../shared/board/chess";
import { EvalBar } from "../../shared/board/EvalBar";
import { MoveInput } from "../../shared/board/MoveInput";
import { RichText } from "../../shared/board/RichText";
import { animationMs, useUserSettings } from "../../shared/settings/settings";
import { BackLink } from "../../shared/ui/BackLink";
import { useReducedMotion } from "../../shared/ui/useReducedMotion";
import { gradePlay, type PlayMoveResponse } from "./api";
import { type PlayAnswers, PlayQuestions } from "./play/PlayQuestions";
import { PlayResult } from "./play/PlayResult";
import { type PlayState, shownMoves } from "./play/playState";
import { pawns, playFeedback } from "./play/playText";
import { type GameSetup, usePlay } from "./play/usePlay";
import { SideChip } from "./SideChip";
import { plyInWords, SIDE_NAMES } from "./sideLabel";
import { FeedbackCard } from "./trainer/FeedbackPanel";
import { MoveList } from "./trainer/MoveList";
import { useAttemptRecording } from "./trainer/useAttemptRecording";
import { useTrainerSounds } from "./trainer/useTrainerSounds";

type SideChoice = BoardSide | "random";

const SIDE_CHOICES: readonly { value: SideChoice; label: string }[] = [
	{ value: "white", label: "White" },
	{ value: "black", label: "Black" },
	{ value: "random", label: "Random" },
];
/** Seeds are below this limit (the API's MAX_SEED + 1). */
const SEED_LIMIT = 2 ** 31;

function newGame(choice: SideChoice): GameSetup {
	const side = choice === "random" ? (Math.random() < 0.5 ? "white" : "black") : choice;
	return { side, seed: Math.floor(Math.random() * SEED_LIMIT) };
}

/** Play against a bot that knows the courses: which opening comes up is not told. */
export function RandomPlayPage() {
	const [choice, setChoice] = useState<SideChoice>("random");
	const [game, setGame] = useState<GameSetup | null>(null);
	const start = () => {
		setGame(newGame(choice));
	};
	return (
		<section className="page trainer-page" aria-labelledby="page-title">
			<h1 id="page-title" className={game ? "visually-hidden" : undefined}>
				Random opening
			</h1>
			{game ? (
				<PlayGame
					key={game.seed}
					setup={game}
					onPlayAgain={start}
					onChangeSide={() => {
						setGame(null);
					}}
				/>
			) : (
				<StartScreen choice={choice} onChoose={setChoice} onStart={start} />
			)}
		</section>
	);
}

interface StartScreenProps {
	choice: SideChoice;
	onChoose: (choice: SideChoice) => void;
	onStart: () => void;
}

function StartScreen({ choice, onChoose, onStart }: StartScreenProps) {
	return (
		<div className="panel play-start">
			<p>
				Play your openings from memory. As White, open with any move from your courses; as
				Black, answer whatever comes. Now and then the opponent leaves your repertoire, and
				you have to find good moves on your own. At the end you evaluate the position.
			</p>
			<fieldset className="segmented">
				<legend className="visually-hidden">Side you play</legend>
				{SIDE_CHOICES.map(({ value, label }) => (
					<label key={value} className="segmented__option">
						<input
							type="radio"
							name="play-side"
							checked={choice === value}
							onChange={() => {
								onChoose(value);
							}}
						/>
						{label}
					</label>
				))}
			</fieldset>
			<button type="button" className="button button--primary" onClick={onStart}>
				Start
			</button>
		</div>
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
			return "Take back and try again.";
		case "finished":
			return "The opening is over.";
		case "error":
			return state.error ?? "Something went wrong.";
	}
}

interface PlayGameProps {
	setup: GameSetup;
	onPlayAgain: () => void;
	onChangeSide: () => void;
}

function PlayGame({ setup, onPlayAgain, onChangeSide }: PlayGameProps) {
	const { state, fen, play, dispatch } = usePlay(setup);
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
		hintsUsed: 0,
		failed: state.memory.failed,
	});
	useTrainerSounds(
		{ ...state, status: state.status === "finished" ? "complete" : state.status },
		settings.sound,
	);

	const submitAnswers = (given: PlayAnswers) => {
		setAnswers(given);
		grade.mutate({ ...setup, moves: state.moves.map((move) => move.uci), ...given });
	};

	const lastMove = shownMoves(state).at(-1);
	const marks: Record<string, BoardMark> = {};
	if (lastMove) {
		const { from, to } = squaresOf(lastMove.uci);
		marks[from] = "last-move";
		marks[to] = "last-move";
	}
	const yourTurn = state.status === "your-turn";

	return (
		<div className="trainer">
			<div className="trainer__board">
				<div className={`board-with-bar${grade.data ? "" : " board-with-bar--no-bar"}`}>
					{/* The evaluation would answer the first question. */}
					{grade.data && <EvalBar fen={fen} orientation={setup.side} />}
					<ChessBoard
						fen={fen}
						orientation={setup.side}
						canMove={yourTurn}
						onMove={play}
						marks={marks}
						animationMs={animationMs(settings.animation_speed, reducedMotion)}
						label={`Chess board. You play ${SIDE_NAMES[setup.side]}. ${statusText(state)}${
							lastMove ? ` Last move: ${lastMove.san}.` : ""
						}`}
					/>
				</div>
				<MoveInput fen={fen} disabled={!yourTurn} onMove={play} />
			</div>

			<div className="trainer__panel">
				<BackLink to="/openings">Openings</BackLink>
				<header className="trainer__header">
					<p className="trainer__line">
						<strong>Random opening</strong>
					</p>
					<p className="chip-row">
						<SideChip side={setup.side} />
					</p>
				</header>
				<p className={`trainer__status trainer__status--${state.status}`} role="status">
					{statusText(state)}
				</p>
				{state.status === "error" && (
					<div className="button-row">
						{state.pendingMove && (
							<button
								type="button"
								className="button"
								onClick={() => {
									dispatch({ type: "take-back" });
								}}
							>
								Take back
							</button>
						)}
						<button type="button" className="button" onClick={onPlayAgain}>
							New game
						</button>
					</div>
				)}
				{state.surprise && <SurpriseNote surprise={state.surprise} />}
				{state.status === "feedback" && state.feedback && (
					<FeedbackCard
						feedback={state.feedback}
						message={playFeedback(state.feedback)}
						showBest={state.moveShown}
						previewShown={state.previewMoves.length > 0}
						onShowPreview={() => {
							dispatch({ type: "show-preview" });
						}}
					>
						{state.moveShown && <AcceptedMoves response={state.feedback} />}
						<div className="button-row">
							<button
								type="button"
								className="button button--primary"
								onClick={() => {
									dispatch({ type: "take-back" });
								}}
							>
								<span aria-hidden="true">↶</span> Take back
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
						</div>
					</FeedbackCard>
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
						onChangeSide={onChangeSide}
					/>
				)}
				<h3 className="trainer__moves-title">Moves</h3>
				<MoveList moves={state.moves} pending={state.pendingMove} />
			</div>
		</div>
	);
}

function AcceptedMoves({ response }: { response: PlayMoveResponse }) {
	const moves = response.expected_moves.map((move) => move.san).join(" or ");
	return (
		<p className="trainer__hint">
			{response.surprise ? "The engine's choice: " : "Your repertoire plays "}
			<RichText text={moves} />. This part now counts as not yet known.
		</p>
	);
}

/** Told after the user has answered it; before that the move looks like any other. */
function SurpriseNote({ surprise }: { surprise: NonNullable<PlayState["surprise"]> }) {
	return (
		<div className="trainer__note" aria-live="polite">
			<h3>Your opponent left the repertoire</h3>
			<p>
				<strong>{surprise.move.san}</strong> ({plyInWords(surprise.ply)}) is not in your
				courses. The engine chose it; it is not opening theory.
				{surprise.loss_cp !== null &&
					` It is about ${pawns(surprise.loss_cp)} pawns worse than the engine's best move.`}{" "}
				Any sound answer counts from here.
			</p>
		</div>
	);
}
