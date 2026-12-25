import { Link, useParams } from "react-router";

import { ChessBoard } from "../../shared/board/ChessBoard";
import { BackLink } from "../../shared/ui/BackLink";
import { QueryState } from "../../shared/ui/QueryState";
import {
	type ItemProgress,
	openingLineId,
	progressById,
	useProgressSummary,
} from "../progress/api";
import { StatusChip } from "../progress/StatusChip";
import { type CourseDetail, type LineListItem, useCourse } from "./api";
import { buildLineTree, type LineNode } from "./lineTree";
import { SideChip } from "./SideChip";
import { plyInWords, SIDE_NAMES } from "./sideLabel";
import { ExplainedText } from "./trainer/ExplainedText";

const ECO_TITLE = "ECO code: the opening's class in the Encyclopaedia of Chess Openings";

function ignoreMove(): void {
	// The start position is shown, not played.
}

/** "Branches at Black's move 4: d6", written out instead of "4...d6". */
function branchText(line: LineListItem): string | null {
	if (line.branch_ply === null) {
		return null;
	}
	const where = plyInWords(line.branch_ply);
	return line.branch_move
		? `Branches at ${where}: ${line.branch_move.san}`
		: `Branches at ${where}`;
}

interface LineTreeProps {
	courseId: string;
	nodes: LineNode[];
	progress: Map<string, ItemProgress>;
}

function LineTree({ courseId, nodes, progress }: LineTreeProps) {
	return (
		<ul className="line-tree">
			{nodes.map(({ line, children }) => {
				const branch = branchText(line);
				return (
					<li key={line.id}>
						<div className="line-tree__item">
							<div className="line-tree__text">
								<span className="line-tree__name">
									{line.name}
									{line.kind === "main" && <span className="tag">Main line</span>}
								</span>
								<span className="line-tree__meta">
									<StatusChip
										progress={progress.get(openingLineId(courseId, line.id))}
									/>
									<span>
										<strong>{line.move_count}</strong> moves
									</span>
									{branch && <span>{branch}</span>}
								</span>
							</div>
							<span className="line-tree__actions">
								<Link
									className="button button--small"
									to={`/openings/${courseId}/train/${line.id}?mode=view`}
									aria-label={`View ${line.name}`}
								>
									View
								</Link>
								<Link
									className="button button--small"
									to={`/openings/${courseId}/train/${line.id}?mode=learn`}
									aria-label={`Learn ${line.name}`}
								>
									Learn
								</Link>
								<Link
									className="button button--small button--primary"
									to={`/openings/${courseId}/train/${line.id}?mode=practice`}
									aria-label={`Practice ${line.name}`}
								>
									Practice
								</Link>
							</span>
						</div>
						{children.length > 0 && (
							<LineTree courseId={courseId} nodes={children} progress={progress} />
						)}
					</li>
				);
			})}
		</ul>
	);
}

function CourseOverview({ course }: { course: CourseDetail }) {
	const summary = useProgressSummary();
	const progress = progressById(summary.data);
	const learned = course.lines.filter(
		(line) => progress.get(openingLineId(course.id, line.id))?.learned,
	).length;
	return (
		<>
			<BackLink to="/openings">Openings</BackLink>
			<header className="page-header">
				<h1 id="page-title">{course.name}</h1>
				<span className="chip-row">
					<SideChip side={course.side} />
					<span className="chip">
						<strong>{learned}</strong> of <strong>{course.lines.length}</strong> lines
						learned
					</span>
					{course.eco_codes.map((code) => (
						<span key={code} className="chip chip--mono" title={ECO_TITLE}>
							<span className="visually-hidden">ECO </span>
							{code}
						</span>
					))}
				</span>
			</header>
			<div className="panel course-intro">
				<figure className="course-intro__board">
					<ChessBoard
						fen={course.start_fen}
						orientation={course.side}
						canMove={false}
						onMove={ignoreMove}
						label={`Where the course starts, seen from ${SIDE_NAMES[course.side]}'s side`}
						animationMs={0}
					/>
					<figcaption className="muted">Where every line starts</figcaption>
				</figure>
				<div className="course-intro__text">
					<ExplainedText
						text={course.summary.text}
						provenance={course.summary.provenance}
					/>
					<div className="button-row">
						<Link
							className="button button--primary"
							to={`/openings/${course.id}/train/${course.main_line_id}?mode=learn`}
						>
							Start with the main line
						</Link>
						<Link className="button" to={`/openings/${course.id}/mixed`}>
							Mixed practice
						</Link>
					</div>
				</div>
			</div>
			<h2>Lines</h2>
			<div className="panel panel--flush">
				<LineTree
					courseId={course.id}
					nodes={buildLineTree(course.lines)}
					progress={progress}
				/>
			</div>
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
