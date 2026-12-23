import { useParams, useSearchParams } from "react-router";

import { PagePlaceholder } from "../../shared/ui/PagePlaceholder";
import { parseTrainingMode } from "./trainingMode";

const MODE_LABELS = { learn: "Learn", practice: "Practice this line" } as const;

export function TrainerPage() {
	const { courseId = "", lineId } = useParams();
	const [searchParams] = useSearchParams();
	const mode = parseTrainingMode(searchParams.get("mode"));

	return (
		<PagePlaceholder title={`Trainer: ${MODE_LABELS[mode]}`}>
			<p>
				The board and explanation panel for course <code>{courseId}</code>
				{lineId ? (
					<>
						, line <code>{lineId}</code>
					</>
				) : (
					", starting with its main line"
				)}
				, will appear here.
			</p>
		</PagePlaceholder>
	);
}
