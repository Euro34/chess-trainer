import type { ReactNode } from "react";

import { RichText } from "../../../shared/board/RichText";
import type { JudgeMoveResponse } from "../api";
import { OpeningCourse } from "../CourseLink";
import { EngineVerdict } from "./EngineVerdict";
import { ProvenanceBadge } from "./ExplainedText";
import { type FeedbackMessage, feedbackMessage } from "./feedback";

interface FeedbackCardProps {
	feedback: Pick<
		JudgeMoveResponse,
		"counts_as_mistake" | "move" | "mistake" | "engine" | "other_opening"
	>;
	message: FeedbackMessage;
	/** Whether the engine's best move may be named (it can give the answer away). */
	showBest: boolean;
	previewShown: boolean;
	onShowPreview: () => void;
	/** What the user can do next. */
	children: ReactNode;
}

interface FeedbackPanelProps {
	feedback: JudgeMoveResponse;
	previewShown: boolean;
	onTakeBack: () => void;
	onContinue: () => void;
	onShowPreview: () => void;
}

/** The verdict on a move: what it was, why, the engine's numbers and what punishes it. */
export function FeedbackCard({
	feedback,
	message,
	showBest,
	previewShown,
	onShowPreview,
	children,
}: FeedbackCardProps) {
	const refutation = feedback.mistake?.refutation ?? [];
	const reply = feedback.engine?.reply;
	const preview =
		refutation.length > 0
			? { label: "Refutation", moves: refutation.map((move) => move.san) }
			: reply
				? { label: "Engine's reply", moves: [reply.san] }
				: null;

	return (
		<section className={`feedback feedback--${message.tone}`} aria-labelledby="feedback-title">
			<header className="feedback__header">
				<span className="feedback__kind">
					<span className="feedback__icon" aria-hidden="true">
						{message.symbol}
					</span>
					{message.label}
				</span>
				{feedback.counts_as_mistake && (
					<span className="badge badge--bad">Counts as a mistake</span>
				)}
			</header>
			<h3 id="feedback-title" className="feedback__title">
				<RichText text={message.title} />
			</h3>
			{message.body && (
				<p className="feedback__body">
					<RichText text={message.body} />
				</p>
			)}
			{feedback.other_opening && <OpeningCourse opening={feedback.other_opening} />}
			{feedback.engine && (
				<EngineVerdict response={feedback} engine={feedback.engine} showBest={showBest} />
			)}
			{preview && (
				<div className="feedback__preview">
					<span className="feedback__preview-label">{preview.label}:</span>
					<span className="move-chips">
						{preview.moves.map((san, index) => (
							<span key={index} className="move-chip">
								<RichText text={san} />
							</span>
						))}
					</span>
					{!previewShown && (
						<button
							type="button"
							className="button button--small"
							onClick={onShowPreview}
						>
							Play it on the board
						</button>
					)}
				</div>
			)}
			{feedback.mistake && (
				<p className="feedback__source">
					<ProvenanceBadge provenance={feedback.mistake.provenance} />
				</p>
			)}
			{children}
		</section>
	);
}

/** What the user sees after a move that did not simply continue the line. */
export function FeedbackPanel({
	feedback,
	previewShown,
	onTakeBack,
	onContinue,
	onShowPreview,
}: FeedbackPanelProps) {
	const canContinue = feedback.result === "side_line" && feedback.continue_allowed;
	return (
		<FeedbackCard
			feedback={feedback}
			message={feedbackMessage(feedback)}
			showBest={feedback.result !== "other_opening" || feedback.engine?.costly === true}
			previewShown={previewShown}
			onShowPreview={onShowPreview}
		>
			<div className="button-row">
				{canContinue && (
					<button type="button" className="button button--primary" onClick={onContinue}>
						Continue there →
					</button>
				)}
				<button
					type="button"
					className={canContinue ? "button" : "button button--primary"}
					onClick={onTakeBack}
				>
					<span aria-hidden="true">↶</span> Take back
				</button>
			</div>
		</FeedbackCard>
	);
}
