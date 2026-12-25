import { useEffect, useRef, useState } from "react";

import {
	ANIMATION_SPEEDS,
	BOARD_THEMES,
	type UserSettings,
	useSaveSettings,
	useUserSettings,
} from "../../shared/settings/settings";
import { useResetProgress } from "../progress/api";

function BoardThemePicker({
	settings,
	onChange,
}: {
	settings: UserSettings;
	onChange: (settings: UserSettings) => void;
}) {
	return (
		<fieldset className="option-grid">
			<legend>Board colours</legend>
			{BOARD_THEMES.map((theme) => (
				<label key={theme.value} className="theme-option" data-board-theme={theme.value}>
					<input
						type="radio"
						name="board-theme"
						value={theme.value}
						checked={settings.board_theme === theme.value}
						onChange={() => {
							onChange({ ...settings, board_theme: theme.value });
						}}
					/>
					<span className="theme-option__swatch" aria-hidden="true">
						<span />
						<span />
						<span />
						<span />
					</span>
					{theme.label}
				</label>
			))}
		</fieldset>
	);
}

function ResetProgress() {
	const reset = useResetProgress();
	const [confirming, setConfirming] = useState(false);
	const confirmRef = useRef<HTMLButtonElement>(null);

	useEffect(() => {
		if (confirming) {
			confirmRef.current?.focus();
		}
	}, [confirming]);

	if (!confirming) {
		return (
			<div className="button-row">
				<button
					type="button"
					className="button button--danger"
					onClick={() => {
						reset.reset();
						setConfirming(true);
					}}
				>
					Reset progress…
				</button>
				{reset.isSuccess && (
					<p role="status">
						Deleted <strong>{reset.data.deleted_attempts}</strong> attempts,{" "}
						<strong>{reset.data.deleted_reviews}</strong> review schedules and{" "}
						<strong>{reset.data.deleted_rated_games}</strong> rated games.
					</p>
				)}
			</div>
		);
	}
	return (
		<div className="confirm" role="group" aria-labelledby="confirm-reset-title">
			<p id="confirm-reset-title">
				<strong>Delete all progress?</strong> Every attempt, review schedule and rating is
				removed. This cannot be undone. Settings and blocked replies are kept.
			</p>
			<div className="button-row">
				<button
					ref={confirmRef}
					type="button"
					className="button button--danger"
					disabled={reset.isPending}
					onClick={() => {
						reset.mutate(undefined, {
							onSettled: () => {
								setConfirming(false);
							},
						});
					}}
				>
					Yes, delete all progress
				</button>
				<button
					type="button"
					className="button"
					onClick={() => {
						setConfirming(false);
					}}
				>
					Cancel
				</button>
			</div>
			{reset.isError && (
				<p role="alert" className="save-status--error">
					Progress could not be reset.
				</p>
			)}
		</div>
	);
}

export function SettingsPage() {
	const settings = useUserSettings();
	const save = useSaveSettings();
	const change = (next: UserSettings) => {
		save.mutate(next);
	};

	return (
		<section className="page" aria-labelledby="page-title">
			<h1 id="page-title">Settings</h1>
			<div className="panel">
				<h2>Board</h2>
				<BoardThemePicker settings={settings} onChange={change} />
				<fieldset className="segmented-field">
					<legend>Piece animation</legend>
					<div className="segmented">
						{ANIMATION_SPEEDS.map((speed) => (
							<label key={speed.value} className="segmented__option">
								<input
									type="radio"
									name="animation"
									value={speed.value}
									checked={settings.animation_speed === speed.value}
									onChange={() => {
										change({ ...settings, animation_speed: speed.value });
									}}
								/>
								{speed.label}
							</label>
						))}
					</div>
				</fieldset>
				<p className="muted">
					Animations are always off when your system asks for reduced motion. The light
					and dark theme is chosen at the bottom of the sidebar.
				</p>
			</div>
			<div className="panel">
				<h2>Sound</h2>
				<label className="toggle">
					<input
						type="checkbox"
						checked={settings.sound}
						onChange={(event) => {
							change({ ...settings, sound: event.target.checked });
						}}
					/>
					Play sounds for moves, mistakes and finished lines
				</label>
			</div>
			{save.isError && (
				<p role="alert" className="save-status--error">
					Settings could not be saved.
				</p>
			)}
			<div className="panel">
				<h2>Progress</h2>
				<p>Your attempts and review schedules are stored only on this computer.</p>
				<ResetProgress />
			</div>
		</section>
	);
}
