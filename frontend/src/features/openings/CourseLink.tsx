import { Link } from "react-router";

import type { OpeningRef } from "./api";

/** A link to a course from the middle of training. A new tab keeps the game on this one. */
export function CourseLink({ id, name }: { id: string; name: string }) {
	return (
		<Link className="pill course-link" to={`/openings/${id}`} target="_blank" rel="noreferrer">
			{name} <span aria-hidden="true">↗</span>
			<span className="visually-hidden">(opens in a new tab)</span>
		</Link>
	);
}

/** Where a mentioned opening can be learned, or nothing if no course is about it. */
export function OpeningCourse({ opening }: { opening: OpeningRef }) {
	if (opening.course_id === null) {
		return null;
	}
	return (
		<p className="opening-course">
			<span>{opening.course_match === "position" ? "Covered in" : "Related course"}:</span>
			<CourseLink id={opening.course_id} name={opening.course_name ?? opening.name} />
		</p>
	);
}
