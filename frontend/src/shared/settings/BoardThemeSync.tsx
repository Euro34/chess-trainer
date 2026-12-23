import { useEffect } from "react";

import { useUserSettings } from "./settings";

/** Puts the chosen board colours on <html>, where the board's CSS variables read them. */
export function BoardThemeSync() {
	const { board_theme: theme } = useUserSettings();
	useEffect(() => {
		document.documentElement.dataset.boardTheme = theme;
	}, [theme]);
	return null;
}
