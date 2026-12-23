import { NavLink, Outlet } from "react-router";

import { ThemeSelect } from "../shared/ui/ThemeSelect";
import { ServerStatus } from "./ServerStatus";

interface NavItem {
	to: string;
	label: string;
	soon?: boolean;
}

const NAV_ITEMS: readonly NavItem[] = [
	{ to: "/", label: "Dashboard" },
	{ to: "/openings", label: "Openings" },
	{ to: "/review", label: "Review" },
	{ to: "/tactics", label: "Tactics", soon: true },
	{ to: "/puzzles", label: "Puzzles", soon: true },
	{ to: "/endgames", label: "Endgames", soon: true },
	{ to: "/sources", label: "Sources" },
	{ to: "/settings", label: "Settings" },
];

export function Layout() {
	return (
		<div className="shell">
			<a className="skip-link" href="#main">
				Skip to content
			</a>
			<header className="shell__header">
				<NavLink to="/" className="brand">
					Chess Trainer
				</NavLink>
				<nav aria-label="Main">
					<ul className="nav">
						{NAV_ITEMS.map((item) => (
							<li key={item.to}>
								<NavLink to={item.to} end={item.to === "/"} className="nav__link">
									{item.label}
									{item.soon ? <span className="nav__soon"> (soon)</span> : null}
								</NavLink>
							</li>
						))}
					</ul>
				</nav>
				<ThemeSelect />
			</header>
			<main id="main" className="shell__main" tabIndex={-1}>
				<Outlet />
			</main>
			<footer className="shell__footer">
				<ServerStatus />
			</footer>
		</div>
	);
}
