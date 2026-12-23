import type { JudgeMoveResponse } from "../api";
import { ProvenanceLabel } from "./ExplainedText";
import { feedbackMessage } from "./feedback";

interface FeedbackPanelProps {
	feedback: JudgeMoveResponse;
	previewShown: boolean;
	onTakeBack: () => void;
	onContinue: () => void;
	onShowPreview: () => void;
}

/** What the user sees after a move that did not simply continue the line. */
export function FeedbackPanel({
	feedback,
	previewShown,
	onTakeBack,
	onContinue,
	onShowPreview,
}: FeedbackPanelProps) {
	const message = feedbackMessage(feedback);
	const canContinue = feedback.result === "side_line" && feedback.continue_allowed;
	const refutation = feedback.mistake?.refutation ?? [];
	const previewLabel =
		refutation.length > 0
			? `Show the refutation (${refutation.map((move) => move.san).join(" ")})`
			: feedback.engine?.reply
				? `Show the engine's reply (${feedback.engine.reply.san})`
				: null;

	return (
		<div className={`feedback feedback--${message.tone}`}>
			<p className="feedback__title">
				<span className="feedback__symbol" aria-hidden="true">
					{message.symbol}
				</span>{" "}
				{message.title}
			</p>
			{message.body && <p>{message.body}</p>}
			{feedback.mistake && <ProvenanceLabel provenance={feedback.mistake.provenance} />}
			{feedback.counts_as_mistake && <p className="feedback__count">Counted as a mistake.</p>}
			<div className="button-row">
				{canContinue && (
					<button type="button" className="button button--primary" onClick={onContinue}>
						Continue there
					</button>
				)}
				{previewLabel && !previewShown && (
					<button type="button" className="button" onClick={onShowPreview}>
						{previewLabel}
					</button>
				)}
				<button
					type="button"
					className={canContinue ? "button" : "button button--primary"}
					onClick={onTakeBack}
				>
					Take back
				</button>
			</div>
		</div>
	);
}
