import { Link } from "react-router";

/** A button-like link back to the parent page: an arrow and the page's name. */
export function BackLink({ to, children }: { to: string; children: string }) {
	return (
		<Link className="back-link" to={to} aria-label={`Back to ${children}`}>
			<svg
				className="back-link__icon"
				viewBox="0 0 20 20"
				width="18"
				height="18"
				aria-hidden="true"
				focusable="false"
			>
				<path
					d="M16 10H4m0 0 5-5m-5 5 5 5"
					fill="none"
					stroke="currentColor"
					strokeWidth="2.2"
					strokeLinecap="round"
					strokeLinejoin="round"
				/>
			</svg>
			<span>{children}</span>
		</Link>
	);
}
