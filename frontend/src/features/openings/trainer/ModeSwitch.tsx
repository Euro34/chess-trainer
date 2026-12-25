import { Link } from "react-router";

import { MODE_LABELS, type PageMode, SWITCH_MODES } from "../trainingMode";

interface ModeSwitchProps {
	courseId: string;
	lineId: string;
	mode: PageMode;
}

/** Learn, Practice or View the same line. */
export function ModeSwitch({ courseId, lineId, mode }: ModeSwitchProps) {
	return (
		<nav className="mode-switch" aria-label="Training mode">
			{SWITCH_MODES.map((option) => (
				<Link
					key={option}
					to={`/openings/${courseId}/train/${lineId}?mode=${option}`}
					className="mode-switch__link"
					aria-current={option === mode ? "page" : undefined}
				>
					{MODE_LABELS[option]}
				</Link>
			))}
		</nav>
	);
}
