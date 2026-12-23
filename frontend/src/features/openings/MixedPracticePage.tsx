import { useParams } from "react-router";

import { QueryState } from "../../shared/ui/QueryState";
import { useCourse, useLine } from "./api";
import { TrainerSession } from "./TrainerPage";

/** Mixed practice: the opponent picks among the course's branches; any course move counts. */
export function MixedPracticePage() {
	const { courseId = "" } = useParams();
	const course = useCourse(courseId);
	// Every line starts from the same position, so the main line is a valid starting point.
	const mainLine = useLine(courseId, course.data?.main_line_id);

	return (
		<section className="page trainer-page" aria-labelledby="page-title">
			<h1 id="page-title" className="visually-hidden">
				Mixed practice
			</h1>
			<QueryState query={course} what="course">
				{(courseData) => (
					<QueryState query={mainLine} what="line">
						{(lineData) => (
							<TrainerSession course={courseData} line={lineData} mode="mixed" />
						)}
					</QueryState>
				)}
			</QueryState>
		</section>
	);
}
