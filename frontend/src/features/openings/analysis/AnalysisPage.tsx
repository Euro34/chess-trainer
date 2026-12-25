import { BackLink } from "../../../shared/ui/BackLink";
import { AnalysisBoard } from "./AnalysisBoard";
import type { AnalysisStart } from "./useAnalysis";

const FROM_THE_START: AnalysisStart = { moves: [], ply: 0 };

/** The analysis on its own, from the start position. */
export function AnalysisPage() {
	return (
		<section className="page trainer-page" aria-labelledby="page-title">
			<h1 id="page-title" className="visually-hidden">
				Analysis board
			</h1>
			<AnalysisBoard
				side="white"
				start={FROM_THE_START}
				back={<BackLink to="/openings">Openings</BackLink>}
			/>
		</section>
	);
}
