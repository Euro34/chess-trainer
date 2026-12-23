import type { ReactNode } from "react";

import type { ThemePreference } from "../theme/theme-context";
import { useTheme } from "../theme/useTheme";

const ICON_SIZE = 20;

function SunIcon() {
	return (
		<svg width={ICON_SIZE} height={ICON_SIZE} viewBox="0 0 24 24" aria-hidden="true">
			<circle cx="12" cy="12" r="4.5" fill="currentColor" />
			<g stroke="currentColor" strokeWidth="2" strokeLinecap="round">
				<path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
			</g>
		</svg>
	);
}

function MoonIcon() {
	return (
		<svg width={ICON_SIZE} height={ICON_SIZE} viewBox="0 0 24 24" aria-hidden="true">
			<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" fill="currentColor" />
		</svg>
	);
}

function MonitorIcon() {
	return (
		<svg width={ICON_SIZE} height={ICON_SIZE} viewBox="0 0 24 24" aria-hidden="true">
			<g fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
				<rect x="3" y="4" width="18" height="12" rx="2" />
				<path d="M12 16v4M8 20h8" />
			</g>
		</svg>
	);
}

const OPTIONS: readonly { value: ThemePreference; label: string; icon: ReactNode }[] = [
	{ value: "light", label: "Light", icon: <SunIcon /> },
	{ value: "dark", label: "Dark", icon: <MoonIcon /> },
	{ value: "system", label: "System", icon: <MonitorIcon /> },
];

/**
 * An icon switch for the colour theme. It is a group of native radio buttons, so arrow keys,
 * focus and screen readers work without custom keyboard code.
 */
export function ThemeSwitch() {
	const { preference, setPreference } = useTheme();

	return (
		<fieldset className="theme-switch">
			<legend className="visually-hidden">Theme</legend>
			{OPTIONS.map((option) => (
				<label key={option.value} className="theme-switch__option" title={option.label}>
					<input
						type="radio"
						name="theme"
						value={option.value}
						checked={preference === option.value}
						onChange={() => {
							setPreference(option.value);
						}}
						className="visually-hidden"
					/>
					{option.icon}
					<span className="visually-hidden">{option.label}</span>
				</label>
			))}
		</fieldset>
	);
}
