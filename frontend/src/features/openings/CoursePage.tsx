import { Link, useParams } from "react-router";

import { QueryState } from "../../shared/ui/QueryState";
import { type CourseDetail, useCourse } from "./api";
import { buildLineTree, type LineNode } from "./lineTree";
import { ExplainedText } from "./trainer/ExplainedText";

function plyLabel(ply: number): string {
	const number = Math.ceil(ply / 2);
	return ply % 2 === 1 ? `${String(number)}.` : `${String(number)}...`;
}

function LineTree({ courseId, nodes }: { courseId: string; nodes: LineNode[] }) {
	return (
		<ul className="line-tree">
			{nodes.map(({ line, children }) => (
				<li key={line.id}>
					<div className="line-tree__item">
						<span className="line-tree__name">
							{line.name}
							{line.kind === "main" && <span className="tag">Main line</span>}
						</span>
						<span className="muted line-tree__meta">
							{line.move_count} moves
							{line.branch_ply !== null &&
								` · branches at move ${plyLabel(line.branch_ply)}`}
						</span>
						<span className="line-tree__actions">
							<Link
								className="button button--small"
								to={`/openings/${courseId}/train/${line.id}?mode=learn`}
								aria-label={`Learn ${line.name}`}
							>
								Learn
							</Link>
							<Link
								className="button button--small"
								to={`/openings/${courseId}/train/${line.id}?mode=practice`}
								aria-label={`Practice ${line.name}`}
							>
								Practice
							</Link>
						</span>
					</div>
					{children.length > 0 && <LineTree courseId={courseId} nodes={children} />}
				</li>
			))}
		</ul>
	);
}

function CourseOverview({ course }: { course: CourseDetail }) {
	return (
		<>
			<h1 id="page-title">{course.name}</h1>
			<p className="muted">
				You play {course.side === "white" ? "White" : "Black"} · {course.lines.length} lines
				· {course.eco_codes.join(", ")}
			</p>
			<ExplainedText text={course.summary.text} provenance={course.summary.provenance} />
			<h2>Lines</h2>
			<LineTree courseId={course.id} nodes={buildLineTree(course.lines)} />
		</>
	);
}

export function CoursePage() {
	const { courseId = "" } = useParams();
	const course = useCourse(courseId);
	return (
		<section className="page" aria-labelledby="page-title">
			<QueryState query={course} what="course">
				{(data) => <CourseOverview course={data} />}
			</QueryState>
		</section>
	);
}
