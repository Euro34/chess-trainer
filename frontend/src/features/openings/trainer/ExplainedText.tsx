import type { Provenance } from "../api";

interface ProvenanceLabelProps {
	provenance: Provenance;
}

/** Every explanation says where it came from: a linked source, or AI with no source. */
export function ProvenanceLabel({ provenance }: ProvenanceLabelProps) {
	if (provenance.origin === "ai") {
		return <span className="provenance provenance--ai">AI-written, not from a source</span>;
	}
	return (
		<span className="provenance provenance--sourced">
			Sourced:{" "}
			<a href={provenance.url} target="_blank" rel="noreferrer">
				{provenance.source_name}
			</a>{" "}
			<span className="provenance__date">(retrieved {provenance.retrieved_at})</span>
		</span>
	);
}

interface ExplainedTextProps {
	text: string;
	provenance: Provenance;
}

/** A paragraph of explanation followed by its provenance label. */
export function ExplainedText({ text, provenance }: ExplainedTextProps) {
	return (
		<div className="explained">
			<p className="explained__text">{text}</p>
			<ProvenanceLabel provenance={provenance} />
		</div>
	);
}
