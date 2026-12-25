import { useMutation } from "@tanstack/react-query";
import { useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router";

import { type BoardArrow, type BoardMark, ChessBoard } from "../../shared/board/ChessBoard";
import { replayUci, squaresOf } from "../../shared/board/chess";
import { EvalBar } from "../../shared/board/EvalBar";
import { MoveInput } from "../../shared/board/MoveInput";
import { animationMs, useUserSettings } from "../../shared/settings/settings";
import { SoundToggle } from "../../shared/settings/SoundToggle";
import { BackLink } from "../../shared/ui/BackLink";
import { QueryState } from "../../shared/ui/QueryState";
import { useReducedMotion } from "../../shared/ui/useReducedMotion";
import { AnalyseButton } from "./analysis/AnalyseButton";
import { AnalysisBoard } from "./analysis/AnalysisBoard";
import { useAnalysis } from "./analysis/useAnalysis";
import { type BlockOut, gradePlay, type PlayPosition, useBlocks } from "./api";
import { CourseLink } from "./CourseLink";
import { NO_ANSWERS, type PlayAnswers } from "./play/answers";
import { BlockedReplies } from "./play/BlockedReplies";
import { BlockReply } from "./play/BlockReply";
import { HintPanel } from "./play/HintPanel";
import { MistakeCard } from "./play/MistakeCard";
import { MoveReview } from "./play/MoveReview";
import { PlayQuestions } from "./play/PlayQuestions";
import { PlayResult } from "./play/PlayResult";
import { blockedFor, type Game, newGame, parseSetup, type PlaySetup } from "./play/playSetup";
import { type PlayState, shownMoves } from "./play/playState";
import { RatingChange } from "./play/RatingChange";
import { useFinishedGame } from "./play/useFinishedGame";
import { usePlay } from "./play/usePlay";
import { SideChip } from "./SideChip";
import { SIDE_NAMES } from "./sideLabel";
import { MoveList } from "./trainer/MoveList";
import { StepControls } from "./trainer/StepControls";
import { useAttemptRecording } from "./trainer/useAttemptRecording";
import { useStepper } from "./trainer/useStepper";
import { useTrainerSounds } from "./trainer/useTrainerSounds";

/** Play against a bot that knows the courses. The setup comes from the Openings page. */
export function RandomPlayPage() {
	const [params] = useSearchParams();
	const blocks = useBlocks();
	const title = useRef<HTMLHeadingElement>(null);
	return (
		<section className="page trainer-page" aria-labelledby="page-title">
			<h1 id="page-title" ref={title} tabIndex={-1} className="visually-hidden">
				Random opening
			</h1>
			{blocks.data ? (
				<PlayTable
					setup={parseSetup(params)}
					blocks={blocks.data}
					onNewGame={() => {
						// The pressed button goes away with the old game; keep the keyboard here.
						title.current?.focus();
					}}
				/>
			) : (
				// Only before the first game: a failed refresh must not end a running one.
				<QueryState query={blocks} what="blocked replies">
					{() => null}
				</QueryState>
			)}
		</section>
	);
}

interface PlayTableProps {
	setup: PlaySetup;
	blocks: readonly BlockOut[];
	onNewGame: () => void;
}

/** One game after another with the same setup. */
function PlayTable({ setup, blocks, onNewGame }: PlayTableProps) {
	const [game, setGame] = useState(() => newGame(setup));
	const startNext = () => {
		setGame(newGame(setup));
		onNewGame();
	};
	return (
		<PlayGame
			key={game.seed}
			game={game}
			blocks={blocks}
			startRating={setup.startRating}
			onPlayAgain={startNext}
		/>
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

/** What it costs to analyse before the game is over, told beforehand. */
const ANALYSIS_COST: Record<Game["mode"], string> = {
	rated: "The analysis shows what to play. This game will go on as training and will not be rated.",
	training:
		"The analysis shows what to play. If this game finishes a course line, it counts as not yet learned.",
};

interface PlayGameProps {
	game: Game;
	blocks: readonly BlockOut[];
	startRating: number;
	onPlayAgain: () => void;
}

function PlayGame({ game: started, blocks, startRating, onPlayAgain }: PlayGameProps) {
	const analysis = useAnalysis();
	// Analysed before the end: it was no longer done from memory, so it is not rated either.
	const [analysed, setAnalysed] = useState(false);
	const game = useMemo<Game>(
		() => (analysed ? { ...started, mode: "training" } : started),
		[started, analysed],
	);
	const blocked = useMemo(() => blockedFor(game.side, blocks), [game.side, blocks]);
	const { state, fen, play, keepMove, askHint, hintStatus, dispatch } = usePlay(game, blocked);
	const settings = useUserSettings();
	const reducedMotion = useReducedMotion();
	const [draft, setDraft] = useState(NO_ANSWERS);
	const [answers, setAnswers] = useState<PlayAnswers | null>(null);
	const grade = useMutation({ mutationFn: gradePlay });
	const rated = game.mode === "rated";
	const finished = state.status === "finished";
	const position: PlayPosition = {
		...game,
		blocked: state.blocked,
		moves: state.moves.map((move) => move.uci),
	};
	const { review, rating } = useFinishedGame(position, startRating, finished);
	const reviewing = grade.isSuccess;
	const { ply, goTo } = useStepper(state.moves.length, reviewing && !analysis.start);
	const viewFen = reviewing
		? replayUci(state.moves.slice(0, ply).map((move) => move.uci)).fen()
		: fen;

	const finishedLine = state.ending?.line;
	// Only a finished course line is saved, with the mistakes made in it. In a game that began
	// as a rated one nobody knows them before the review.
	const mistakes = started.mode === "rated" ? review.data?.mistakes : state.memory.mistakes;
	const recording = useAttemptRecording(finishedLine?.course_id ?? "", "play", {
		attempt: 0,
		lineId: finishedLine?.line_id ?? "",
		status: finishedLine && mistakes !== undefined ? "complete" : "your-turn",
		mistakes: mistakes ?? 0,
		hintsUsed: state.memory.hints,
		failed: state.memory.failed || analysed,
	});
	const playPremoveSound = useTrainerSounds(
		{ ...state, status: finished ? "complete" : state.status },
		settings.sound,
	);

	const submitAnswers = (given: PlayAnswers) => {
		setAnswers(given);
		grade.mutate({ ...position, ...given });
	};

	const lastMove = reviewing ? state.moves[ply - 1] : shownMoves(state).at(-1);
	const marks: Record<string, BoardMark> = {};
	if (lastMove) {
		const { from, to } = squaresOf(lastMove.uci);
		marks[from] = "last-move";
		marks[to] = "last-move";
	}
	const yourTurn = state.status === "your-turn";
	const usersMoveIsLast = (state.moves.length % 2 === 1) === (game.side === "white");
	const botIndex = state.moves.length - (usersMoveIsLast ? 2 : 1);
	const botMove = state.moves[botIndex];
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

	const openAnalysis = () => {
		if (!finished) {
			setAnalysed(true);
		}
		// A move that is being judged or was called a mistake can be analysed too.
		const moves = [...state.moves, ...(state.pendingMove ? [state.pendingMove] : [])];
		analysis.open({ moves, ply: reviewing ? ply : moves.length });
	};
	if (analysis.start) {
		return (
			<AnalysisBoard
				side={game.side}
				start={analysis.start}
				back={
					<button type="button" className="button" onClick={analysis.close}>
						<span aria-hidden="true">←</span> Back to the game
					</button>
				}
			/>
		);
	}

	return (
		<div className="trainer trainer--game">
			<div className="trainer__board">
				<div className="board-with-bar">
					{reviewing ? (
						<EvalBar fen={viewFen} orientation={game.side} />
					) : (
						<HiddenEvalBar />
					)}
					<ChessBoard
						fen={viewFen}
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
				{reviewing ? (
					<StepControls
						ply={ply}
						total={state.moves.length}
						goTo={goTo}
						label="Step through the game"
					/>
				) : (
					<div className="board-tools">
						<MoveInput fen={fen} disabled={!yourTurn} onMove={play} />
						<SoundToggle />
					</div>
				)}
				<AnalyseButton
					cost={finished || analysed ? null : ANALYSIS_COST[game.mode]}
					autoFocus={analysis.returned}
					onAnalyse={openAnalysis}
				/>
			</div>

			<div className="trainer__panel">
				<div className="game-bar">
					<BackLink to="/openings">Openings</BackLink>
					<button type="button" className="button button--small" onClick={onPlayAgain}>
						<span aria-hidden="true">↻</span> New game
					</button>
				</div>
				{!reviewing && <CurrentOpening state={state} game={game} />}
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
						draft={draft}
						onChange={setDraft}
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
						rated={started.mode === "rated"}
						analysed={analysed}
						answers={answers}
						grade={grade.data}
						recording={recording}
						ratingChange={
							rated && !review.isError ? (
								<RatingChange side={game.side} query={rating} />
							) : null
						}
						onPlayAgain={onPlayAgain}
					>
						<QueryState query={review} what="review">
							{(data) => (
								<MoveReview
									review={data}
									side={game.side}
									fen={viewFen}
									ply={ply}
									onSelect={goTo}
									stops={state.stops}
								/>
							)}
						</QueryState>
					</PlayResult>
				)}
				{!reviewing && (
					<div className="game-moves">
						<h2 className="trainer__moves-title">Moves</h2>
						<MoveList
							moves={state.moves}
							pending={state.pendingMove}
							costs={state.costs}
						/>
						{botIndex >= 0 && botMove && (
							<BlockReply
								key={botIndex}
								side={game.side}
								before={state.moves.slice(0, botIndex)}
								reply={botMove}
							/>
						)}
					</div>
				)}
				{!rated && !state.ending && (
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
				<BlockedReplies side={game.side} moves={state.moves} />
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
function CurrentOpening({ state, game }: { state: PlayState; game: Game }) {
	const { opening } = state;
	return (
		<div className="current-opening">
			<p className="chip-row">
				<SideChip side={game.side} />
				<span className="chip">{game.mode === "rated" ? "Rated" : "Training"}</span>
			</p>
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
