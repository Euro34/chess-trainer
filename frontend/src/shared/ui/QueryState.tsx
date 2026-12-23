import type { UseQueryResult } from "@tanstack/react-query";
import type { ReactNode } from "react";

import { ApiError } from "../api/client";

interface QueryStateProps<T> {
	query: UseQueryResult<T>;
	/** What is loading, e.g. "course", used in the messages. */
	what: string;
	children: (data: T) => ReactNode;
}

/** Loading and error states for a query, then its data. */
export function QueryState<T>({ query, what, children }: QueryStateProps<T>) {
	if (query.isPending) {
		return (
			<p className="muted" role="status">
				Loading {what}…
			</p>
		);
	}
	if (query.isError) {
		const notFound = query.error instanceof ApiError && query.error.status === 404;
		return (
			<div className="notice notice--error" role="alert">
				<p className="notice__label">{notFound ? "Not found" : "Could not load"}</p>
				<p>{notFound ? `This ${what} does not exist.` : query.error.message}</p>
				{!notFound && (
					<button
						type="button"
						className="button"
						onClick={() => {
							void query.refetch();
						}}
					>
						Try again
					</button>
				)}
			</div>
		);
	}
	return <>{children(query.data)}</>;
}
