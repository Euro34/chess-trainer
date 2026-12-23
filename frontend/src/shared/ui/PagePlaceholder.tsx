import type { ReactNode } from "react";

interface PagePlaceholderProps {
	title: string;
	/** What this page will do once it is built. */
	children: ReactNode;
}

/** A page whose route exists but whose feature is not built yet. */
export function PagePlaceholder({ title, children }: PagePlaceholderProps) {
	return (
		<section className="page" aria-labelledby="page-title">
			<h1 id="page-title">{title}</h1>
			<div className="notice">
				<p className="notice__label">Not built yet</p>
				{children}
			</div>
		</section>
	);
}
