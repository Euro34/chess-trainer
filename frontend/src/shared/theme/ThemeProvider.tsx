import { type ReactNode, useEffect, useMemo, useState, useSyncExternalStore } from "react";

import {
	ThemeContext,
	type ResolvedTheme,
	type ThemeContextValue,
	type ThemePreference,
} from "./theme-context";

export const THEME_STORAGE_KEY = "chess-trainer.theme";
const DARK_QUERY = "(prefers-color-scheme: dark)";
const PREFERENCES: readonly ThemePreference[] = ["system", "light", "dark"];

function readStoredPreference(): ThemePreference {
	const stored = localStorage.getItem(THEME_STORAGE_KEY);
	return PREFERENCES.find((preference) => preference === stored) ?? "system";
}

function subscribeToSystemTheme(onChange: () => void): () => void {
	// jsdom and some old browsers have no matchMedia; then the system theme is treated as light.
	if (typeof window.matchMedia !== "function") {
		return () => undefined;
	}
	const query = window.matchMedia(DARK_QUERY);
	query.addEventListener("change", onChange);
	return () => {
		query.removeEventListener("change", onChange);
	};
}

function systemPrefersDark(): boolean {
	return typeof window.matchMedia === "function" && window.matchMedia(DARK_QUERY).matches;
}

/** Keeps the <html data-theme> attribute in step with the user's choice and the OS setting. */
export function ThemeProvider({ children }: { children: ReactNode }) {
	const [preference, setPreferenceState] = useState(readStoredPreference);
	const prefersDark = useSyncExternalStore(subscribeToSystemTheme, systemPrefersDark);
	const resolved: ResolvedTheme =
		preference === "system" ? (prefersDark ? "dark" : "light") : preference;

	useEffect(() => {
		document.documentElement.dataset.theme = resolved;
	}, [resolved]);

	const value = useMemo<ThemeContextValue>(
		() => ({
			preference,
			resolved,
			setPreference: (next) => {
				localStorage.setItem(THEME_STORAGE_KEY, next);
				setPreferenceState(next);
			},
		}),
		[preference, resolved],
	);

	return <ThemeContext value={value}>{children}</ThemeContext>;
}
