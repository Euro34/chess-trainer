import { useState } from "react";

import type { MoveOut } from "../api";

/** What the analysis begins with: a game or line, and the position in it that was shown. */
export interface AnalysisStart {
	moves: readonly MoveOut[];
	ply: number;
}

/** Whether a page shows its own board or the analysis. The page keeps its state meanwhile. */
export function useAnalysis() {
	const [start, setStart] = useState<AnalysisStart | null>(null);
	const [returned, setReturned] = useState(false);
	return {
		start,
		/** True once the user has come back, so the button can take the focus again. */
		returned,
		open: (from: AnalysisStart) => {
			setStart(from);
		},
		close: () => {
			setStart(null);
			setReturned(true);
		},
	};
}
