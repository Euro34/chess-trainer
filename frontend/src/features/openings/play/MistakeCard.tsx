import type { ReactNode } from "react";

import { RichText } from "../../../shared/board/RichText";
import type { PlayMoveResponse } from "../api";
import { OpeningCourse } from "../CourseLink";
import { ProvenanceBadge } from "../trainer/ExplainedText";
import { mistakeText } from "./playText";

interface MistakeCardProps {
	response: PlayMoveResponse;
	moveShown: boolean;
	previewShown: boolean;
	onShowPreview: () => void;
	/** What the user can do next. */
	children: ReactNode;
}

/** Why the game stopped: what the move costs, what punishes it and how to go on. */
export function MistakeCard({
	response,
	moveShown,
	previewShown,
	onShowPreview,
	children,
}: MistakeCardProps) {
	const { title, body } = mistakeText(response);
	const reply = response.engine?.reply;
	const refutation = response.mistake?.refutation ?? (reply ? [reply] : []);
	const tone = response.counts_as_mistake ? "bad" : "neutral";
	return (
		<section className={`mistake mistake--${tone}`} aria-labelledby="mistake-title">
			<h2 id="mistake-title" className="mistake__title">
				<span aria-hidden="true">{response.counts_as_mistake ? "✗" : "?"}</span>
				<span>
					<RichText text={title} />
				</span>
			</h2>
			<p>
				<RichText text={body} />
			</p>
			{response.other_opening && <OpeningCourse opening={response.other_opening} />}
			{refutation.length > 0 && (
				<p className="mistake__reply">
					<span>
						Answer: <strong>{refutation.map((move) => move.san).join(" ")}</strong>
					</span>
					{!previewShown && (
						<button
							type="button"
							className="button button--small"
							onClick={onShowPreview}
						>
							Show on the board
						</button>
					)}
				</p>
			)}
			{moveShown && (
				<p>
					{response.in_repertoire ? "Your courses play " : "The engine's choice: "}
					<strong>{response.expected_moves.map((move) => move.san).join(" or ")}</strong>.
					This part now counts as not yet known.
				</p>
			)}
			{response.mistake && <ProvenanceBadge provenance={response.mistake.provenance} />}
			<div className="button-row">{children}</div>
		</section>
	);
}
