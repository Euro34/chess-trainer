import { Link, useRouteError } from "react-router";

/** Shown when a page throws while rendering, instead of a blank screen. */
export function RouteErrorPage() {
	const error = useRouteError();
	const message = error instanceof Error ? error.message : "An unexpected error occurred.";
	return (
		<main className="page" id="main">
			<h1>Something went wrong</h1>
			<p role="alert">{message}</p>
			<p>
				<Link to="/">Go to the dashboard</Link>
			</p>
		</main>
	);
}
