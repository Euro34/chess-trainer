import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPut } from "../api/client";
import type { components } from "../api/schema";

export type UserSettings = components["schemas"]["UserSettings"];
export type BoardTheme = UserSettings["board_theme"];
export type AnimationSpeed = UserSettings["animation_speed"];

export const DEFAULT_SETTINGS: UserSettings = {
	board_theme: "green",
	sound: true,
	animation_speed: "normal",
};

export const BOARD_THEMES: readonly { value: BoardTheme; label: string }[] = [
	{ value: "green", label: "Green" },
	{ value: "brown", label: "Brown" },
	{ value: "blue", label: "Blue" },
	{ value: "grey", label: "Grey" },
];

export const ANIMATION_SPEEDS: readonly { value: AnimationSpeed; label: string; ms: number }[] = [
	{ value: "off", label: "Off", ms: 0 },
	{ value: "fast", label: "Fast", ms: 120 },
	{ value: "normal", label: "Normal", ms: 250 },
	{ value: "slow", label: "Slow", ms: 450 },
];

const SETTINGS_KEY = ["settings"];

/** The saved settings; the defaults while loading or if the server cannot be reached. */
export function useUserSettings(): UserSettings {
	const query = useQuery({
		queryKey: SETTINGS_KEY,
		queryFn: ({ signal }) => apiGet<UserSettings>("/settings", { signal }),
		staleTime: Infinity,
	});
	return query.data ?? DEFAULT_SETTINGS;
}

export function useSaveSettings() {
	const client = useQueryClient();
	return useMutation({
		mutationFn: (settings: UserSettings) => apiPut<UserSettings>("/settings", settings),
		// Show the choice at once; the server's answer confirms it.
		onMutate: (settings) => {
			client.setQueryData(SETTINGS_KEY, settings);
		},
		onSettled: () => client.invalidateQueries({ queryKey: SETTINGS_KEY }),
	});
}

/** Milliseconds for piece animations: the setting, or none if the OS asks for less motion. */
export function animationMs(speed: AnimationSpeed, reducedMotion: boolean): number {
	if (reducedMotion) {
		return 0;
	}
	return ANIMATION_SPEEDS.find((option) => option.value === speed)?.ms ?? 0;
}
