import { useId, useState } from "react";
import { Link } from "react-router";

import { QueryState } from "../../shared/ui/QueryState";
import { type CourseListItem, useCourses } from "./api";

type SideFilter = "all" | "white" | "black";

const SIDE_FILTERS: { value: SideFilter; label: string }[] = [
	{ value: "all", label: "Both sides" },
	{ value: "white", label: "I play White" },
	{ value: "black", label: "I play Black" },
];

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
	const [side, setSide] = useState<SideFilter>("all");
	const [search, setSearch] = useState("");
	const searchId = useId();

	return (
		<section className="page" aria-labelledby="page-title">
			<h1 id="page-title">Openings</h1>
			<div className="filters">
				<fieldset className="segmented">
					<legend className="visually-hidden">Side</legend>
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
								<li key={course.id} className="card">
									<h2 className="card__title">
										<Link to={`/openings/${course.id}`}>{course.name}</Link>
									</h2>
									<p className="muted">
										You play {course.side === "white" ? "White" : "Black"} ·{" "}
										{course.line_count} line{course.line_count === 1 ? "" : "s"}{" "}
										· {course.eco_codes.join(", ")}
									</p>
								</li>
							))}
						</ul>
					);
				}}
			</QueryState>
		</section>
	);
}
