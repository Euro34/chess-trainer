import type { ChangeEvent } from "react";

import type { ThemePreference } from "../theme/theme-context";
import { useTheme } from "../theme/useTheme";

const OPTIONS: readonly { value: ThemePreference; label: string }[] = [
	{ value: "system", label: "System" },
	{ value: "light", label: "Light" },
	{ value: "dark", label: "Dark" },
];

export function ThemeSelect() {
	const { preference, setPreference } = useTheme();

	function handleChange(event: ChangeEvent<HTMLSelectElement>) {
		const chosen = OPTIONS.find((option) => option.value === event.target.value);
		if (chosen) {
			setPreference(chosen.value);
		}
	}

	return (
		<label className="theme-select">
			<span>Theme</span>
			<select value={preference} onChange={handleChange}>
				{OPTIONS.map((option) => (
					<option key={option.value} value={option.value}>
						{option.label}
					</option>
				))}
			</select>
		</label>
	);
}
