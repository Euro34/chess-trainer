interface ComingSoonPageProps {
	title: string;
	description: string;
}

/** Shown for training types that have a place in the app but no content yet. */
export function ComingSoonPage({ title, description }: ComingSoonPageProps) {
	return (
		<section className="page" aria-labelledby="page-title">
			<h1 id="page-title">{title}</h1>
			<div className="notice">
				<p className="notice__label">Coming soon</p>
				<p>{description}</p>
			</div>
		</section>
	);
}
