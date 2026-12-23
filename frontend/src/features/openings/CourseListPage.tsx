import { useId, useState } from "react";
import { Link } from "react-router";

import { QueryState } from "../../shared/ui/QueryState";
import { type ProgressSummary, useProgressSummary } from "../progress/api";
import { type CourseListItem, useCourses } from "./api";
import { SideChip } from "./SideChip";

type SideFilter = "all" | "white" | "black";

const SIDE_FILTERS: { value: SideFilter; label: string }[] = [
	{ value: "all", label: "All" },
	{ value: "white", label: "White" },
	{ value: "black", label: "Black" },
];

/** Lines of a course that FSRS has moved to long-term review. */
function learnedCount(summary: ProgressSummary | undefined, courseId: string): number {
	return (summary?.items ?? []).filter((item) => item.group_id === courseId && item.learned)
		.length;
}

function matches(course: CourseListItem, side: SideFilter, search: string): boolean {
	const text = search.trim().toLowerCase();
	return (
		(side === "all" || course.side === side) &&
		(text === "" ||
			course.name.toLowerCase().includes(text) ||
			course.eco_codes.some((code) => code.toLowerCase() === text))
	);
}

export function CourseListPage() {
	const courses = useCourses();
	const progress = useProgressSummary();
	const [side, setSide] = useState<SideFilter>("all");
	const [search, setSearch] = useState("");
	const searchId = useId();

	return (
		<section className="page" aria-labelledby="page-title">
			<h1 id="page-title">Openings</h1>
			<div className="filters">
				<fieldset className="segmented">
					<legend className="visually-hidden">Side you play</legend>
					{SIDE_FILTERS.map((filter) => (
						<label key={filter.value} className="segmented__option">
							<input
								type="radio"
								name="side"
								value={filter.value}
								checked={side === filter.value}
								onChange={() => {
									setSide(filter.value);
								}}
							/>
							{filter.label}
						</label>
					))}
				</fieldset>
				<div className="filters__search">
					<label htmlFor={searchId}>Search</label>
					<input
						id={searchId}
						type="search"
						value={search}
						placeholder="Name or ECO code"
						onChange={(event) => {
							setSearch(event.target.value);
						}}
					/>
				</div>
			</div>
			<QueryState query={courses} what="courses">
				{(items) => {
					const shown = items.filter((course) => matches(course, side, search));
					if (items.length === 0) {
						return <p className="muted">No courses are installed yet.</p>;
					}
					if (shown.length === 0) {
						return <p className="muted">No course matches these filters.</p>;
					}
					return (
						<ul className="card-list">
							{shown.map((course) => (
								<li key={course.id}>
									<Link className="card card--link" to={`/openings/${course.id}`}>
										<h2 className="card__title">{course.name}</h2>
										<span className="chip-row">
											<SideChip side={course.side} />
											<span className="chip">
												<strong>
													{learnedCount(progress.data, course.id)}
												</strong>{" "}
												of <strong>{course.line_count}</strong> learned
											</span>
											{course.eco_codes.map((code) => (
												<span key={code} className="chip chip--mono">
													<span className="visually-hidden">ECO </span>
													{code}
												</span>
											))}
										</span>
										<span className="card__cta" aria-hidden="true">
											Open course →
										</span>
									</Link>
								</li>
							))}
						</ul>
					);
				}}
			</QueryState>
		</section>
	);
}
