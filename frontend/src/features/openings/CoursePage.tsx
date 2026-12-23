import { useParams } from "react-router";

import { PagePlaceholder } from "../../shared/ui/PagePlaceholder";

export function CoursePage() {
	const { courseId = "" } = useParams();
	return (
		<PagePlaceholder title="Course">
			<p>
				The overview of course <code>{courseId}</code> and a tree of its main and side lines
				will appear here.
			</p>
		</PagePlaceholder>
	);
}
