import { RichText } from "../../../shared/board/RichText";
import type { Provenance } from "../api";

interface ProvenanceBadgeProps {
	provenance: Provenance;
}

/** Every explanation says where it came from: a linked source, or AI with no source. */
export function ProvenanceBadge({ provenance }: ProvenanceBadgeProps) {
	if (provenance.origin === "ai") {
		return (
			<span
				className="badge badge--ai"
				title="Written by AI to fill a gap. No source makes this claim."
			>
				<span aria-hidden="true">✦</span> AI-written
				<span className="visually-hidden">, not from a source</span>
			</span>
		);
	}
	return (
		<a
			className="badge badge--sourced"
			href={provenance.url}
			target="_blank"
			rel="noreferrer"
			title={`Paraphrased from ${provenance.source_name}, retrieved ${provenance.retrieved_at}. Opens in a new tab.`}
		>
			<span aria-hidden="true">↗</span> Source: {provenance.source_name}
			<span className="visually-hidden">
				{" "}
				(retrieved {provenance.retrieved_at}, opens in a new tab)
			</span>
		</a>
	);
}

interface ExplainedTextProps {
	text: string;
	provenance: Provenance;
}

/** A paragraph of explanation followed by its provenance badge. */
export function ExplainedText({ text, provenance }: ExplainedTextProps) {
	return (
		<div className="explained">
			<p className="explained__text">
				<RichText text={text} />
			</p>
			<ProvenanceBadge provenance={provenance} />
		</div>
	);
}
