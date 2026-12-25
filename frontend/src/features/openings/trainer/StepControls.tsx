interface StepControlsProps {
	ply: number;
	total: number;
	goTo: (ply: number) => void;
	/** What is stepped through, e.g. "Step through the line". */
	label: string;
}

/** Buttons under the board that step through a line or a finished game. */
export function StepControls({ ply, total, goTo, label }: StepControlsProps) {
	const button = (target: number, name: string, symbol: string, disabled: boolean) => (
		<button
			type="button"
			className="button"
			onClick={() => {
				goTo(target);
			}}
			disabled={disabled}
			aria-label={name}
		>
			<span aria-hidden="true">{symbol}</span>
		</button>
	);
	return (
		<div>
			<div className="viewer-controls" role="group" aria-label={label}>
				{button(0, "Go to the start", "⏮", ply === 0)}
				{button(ply - 1, "Previous move", "◀", ply === 0)}
				<span className="viewer-controls__position">
					{String(ply)} / {String(total)}
				</span>
				{button(ply + 1, "Next move", "▶", ply === total)}
				{button(total, "Go to the end", "⏭", ply === total)}
			</div>
			<p className="muted viewer-controls__hint">
				Keys: ← and → step through the moves, Home and End jump.
			</p>
		</div>
	);
}
