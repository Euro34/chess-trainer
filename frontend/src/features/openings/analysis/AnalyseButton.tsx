import { useState } from "react";

interface AnalyseButtonProps {
	/** What it costs to look now, told before it happens. Null when it costs nothing. */
	cost: string | null;
	autoFocus: boolean;
	onAnalyse: () => void;
}

/** Opens the free analysis of the position on the board. */
export function AnalyseButton({ cost, autoFocus, onAnalyse }: AnalyseButtonProps) {
	const [asking, setAsking] = useState(false);
	if (asking && cost !== null) {
		return (
			<div className="analyse" role="group" aria-label="Analyse now?">
				<p role="status">{cost}</p>
				<div className="button-row">
					<button
						type="button"
						className="button button--primary"
						autoFocus
						onClick={onAnalyse}
					>
						Analyse anyway
					</button>
					<button
						type="button"
						className="button"
						onClick={() => {
							setAsking(false);
						}}
					>
						Keep playing
					</button>
				</div>
			</div>
		);
	}
	return (
		<div className="analyse">
			<button
				type="button"
				className="button"
				autoFocus={autoFocus}
				onClick={() => {
					if (cost === null) {
						onAnalyse();
					} else {
						setAsking(true);
					}
				}}
			>
				Analyse
			</button>
		</div>
	);
}
