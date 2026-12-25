import { useQuery } from "@tanstack/react-query";

import { apiGet } from "../../shared/api/client";
import type { components } from "../../shared/api/schema";
import { QueryState } from "../../shared/ui/QueryState";

type SourcesResponse = components["schemas"]["SourcesResponse"];

const USE_NAMES = {
	moves: "Moves",
	explanations: "Explanations",
	popularity: "Popularity",
	"trap-moves": "Trap moves",
};

function useSources() {
	return useQuery({
		queryKey: ["sources"],
		queryFn: ({ signal }) => apiGet<SourcesResponse>("/sources", { signal }),
		staleTime: Infinity,
	});
}

export function SourcesPage() {
	const sources = useSources();
	return (
		<section className="page" aria-labelledby="page-title">
			<h1 id="page-title">Sources</h1>
			<p>
				Every move comes from a source below. Explanations are either paraphrased from a
				source, with a link to the exact page, or written by AI to fill a gap and marked{" "}
				<span className="badge badge--ai">✦ AI-written</span>. AI never chooses moves.
			</p>
			<QueryState query={sources} what="sources">
				{(data) => (
					<>
						<div className="stat-panels">
							<article className="panel stat-panel">
								<h2 className="stat-panel__title">Sourced texts</h2>
								<p className="stat-panel__value">
									<strong>{data.total_sourced}</strong>
								</p>
							</article>
							<article className="panel stat-panel">
								<h2 className="stat-panel__title">AI-written texts</h2>
								<p className="stat-panel__value">
									<strong>{data.total_ai}</strong>
								</p>
							</article>
						</div>

						<h2>Sources and licences</h2>
						<ul className="source-list">
							{data.sources.map((source) => (
								<li key={source.id} className="panel source-card">
									<h3 className="source-card__title">{source.name}</h3>
									<p className="chip-row">
										{source.used_for.map((use) => (
											<span key={use} className="chip">
												{USE_NAMES[use]}
											</span>
										))}
										<span className="chip">
											<strong>{source.sourced_text_count}</strong> sourced
											texts
										</span>
									</p>
									<p>
										Licence: <strong>{source.license}</strong>{" "}
										<span className="muted">(checked {source.checked_at})</span>
									</p>
									<p className="button-row">
										<a
											className="button button--small"
											href={source.url}
											target="_blank"
											rel="noreferrer"
										>
											Visit source <span aria-hidden="true">↗</span>
										</a>
										<a
											className="button button--small"
											href={source.license_url}
											target="_blank"
											rel="noreferrer"
										>
											Read licence <span aria-hidden="true">↗</span>
										</a>
									</p>
								</li>
							))}
						</ul>

						<h2>Texts per course</h2>
						<table className="data-table">
							<thead>
								<tr>
									<th scope="col">Course</th>
									<th scope="col">Sourced</th>
									<th scope="col">AI-written</th>
								</tr>
							</thead>
							<tbody>
								{data.courses.map((course) => (
									<tr key={course.course_id}>
										<th scope="row">{course.course_name}</th>
										<td>{course.sourced}</td>
										<td>{course.ai}</td>
									</tr>
								))}
							</tbody>
						</table>

						<h2>Licences of this app</h2>
						<p>
							Course content is released under <strong>CC BY-SA 4.0</strong>, because
							many explanations paraphrase Wikibooks text under that licence. The
							program code is <strong>GPL-3.0-or-later</strong>. Details are in{" "}
							<code>content/LICENSE.md</code> and <code>content/SOURCES.md</code>.
						</p>
					</>
				)}
			</QueryState>
		</section>
	);
}
