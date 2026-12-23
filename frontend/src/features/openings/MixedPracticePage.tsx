import { useParams } from "react-router";

import { PagePlaceholder } from "../../shared/ui/PagePlaceholder";

export function MixedPracticePage() {
	const { courseId = "" } = useParams();
	return (
		<PagePlaceholder title="Mixed practice">
			<p>
				Practice across all lines of course <code>{courseId}</code> will appear here. The
				opponent will choose among the course's branches.
			</p>
		</PagePlaceholder>
	);
}
