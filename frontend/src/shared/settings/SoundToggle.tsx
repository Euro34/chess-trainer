import { useSaveSettings, useUserSettings } from "./settings";

/** Switches the board sounds on or off without leaving the board. */
export function SoundToggle() {
	const settings = useUserSettings();
	const save = useSaveSettings();
	const label = settings.sound ? "Sound on" : "Sound off";
	return (
		<button
			type="button"
			className="button icon-button"
			aria-pressed={settings.sound}
			aria-label="Sound"
			title={label}
			onClick={() => {
				save.mutate({ ...settings, sound: !settings.sound });
			}}
		>
			<svg
				viewBox="0 0 24 24"
				width="20"
				height="20"
				fill="none"
				stroke="currentColor"
				strokeWidth="2"
				strokeLinecap="round"
				strokeLinejoin="round"
				aria-hidden="true"
			>
				<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z" fill="currentColor" />
				{settings.sound ? (
					<path d="M15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a7.8 7.8 0 0 1 0 11" />
				) : (
					<path d="M16 9.5l5 5M21 9.5l-5 5" />
				)}
			</svg>
		</button>
	);
}
