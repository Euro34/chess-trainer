import { NavLink, Outlet } from "react-router";

import { BoardThemeSync } from "../shared/settings/BoardThemeSync";
import { Logo } from "../shared/ui/Logo";
import { ThemeSwitch } from "../shared/ui/ThemeSwitch";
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
	{ to: "/my-games", label: "My Games", soon: true },
	{ to: "/tactics", label: "Tactics", soon: true },
	{ to: "/puzzles", label: "Puzzles", soon: true },
	{ to: "/endgames", label: "Endgames", soon: true },
	{ to: "/sources", label: "Sources" },
	{ to: "/settings", label: "Settings" },
];

export function Layout() {
	return (
		<div className="shell">
			<BoardThemeSync />
			<a className="skip-link" href="#main">
				Skip to content
			</a>
			<aside className="sidebar">
				<NavLink to="/" className="brand">
					<Logo />
					<span>Chess Trainer</span>
				</NavLink>
				<nav aria-label="Main" className="sidebar__nav">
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
				<div className="sidebar__footer">
					<ThemeSwitch />
				</div>
			</aside>
			<div className="shell__content">
				<main id="main" className="shell__main" tabIndex={-1}>
					<Outlet />
				</main>
				<footer className="shell__footer">
					<ServerStatus />
				</footer>
			</div>
		</div>
	);
}
