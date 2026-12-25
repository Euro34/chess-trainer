import { useState } from "react";
import { Link } from "react-router";

import { ChessBoard } from "../../../shared/board/ChessBoard";
import { replayUci } from "../../../shared/board/chess";
import { DEFAULT_SETUP, playUrl, SIDE_CHOICES, SURPRISE_CHOICES } from "./playSetup";

const START_FEN = replayUci([]).fen();

interface ChoiceProps<T extends string> {
	legend: string;
	name: string;
	choices: readonly { value: T; label: string }[];
	selected: T;
	onSelect: (value: T) => void;
}

function Choice<T extends string>({ legend, name, choices, selected, onSelect }: ChoiceProps<T>) {
	return (
		<fieldset className="play-start__choice">
			<legend>{legend}</legend>
			<div className="segmented segmented--fill">
				{choices.map(({ value, label }) => (
					<label key={value} className="segmented__option">
						<input
							type="radio"
							name={name}
							checked={selected === value}
							onChange={() => {
								onSelect(value);
							}}
						/>
						{label}
					</label>
				))}
			</div>
		</fieldset>
	);
}

/** Set up a random opening right on the Openings page: side, surprises, start. */
export function PlayStart() {
	const [setup, setSetup] = useState(DEFAULT_SETUP);
	const surprise = SURPRISE_CHOICES.find((choice) => choice.value === setup.surprise);
	return (
		<section className="play-start" aria-labelledby="play-start-title">
			<div className="play-start__board" aria-hidden="true">
				<ChessBoard
					fen={START_FEN}
					orientation={setup.side === "black" ? "black" : "white"}
					canMove={false}
					onMove={() => undefined}
					label="Start position"
					animationMs={0}
				/>
			</div>
			<div className="play-start__panel">
				<div>
					<h2 id="play-start-title" className="play-start__title">
						Random opening
					</h2>
					<p className="muted">
						Play your openings from memory against a bot, then evaluate the position.
					</p>
				</div>
				<Choice
					legend="Play as"
					name="play-side"
					choices={SIDE_CHOICES}
					selected={setup.side}
					onSelect={(side) => {
						setSetup({ ...setup, side });
					}}
				/>
				<div>
					<Choice
						legend="Surprise moves"
						name="play-surprise"
						choices={SURPRISE_CHOICES}
						selected={setup.surprise}
						onSelect={(value) => {
							setSetup({ ...setup, surprise: value });
						}}
					/>
					<p className="muted play-start__hint" aria-live="polite">
						{surprise?.description}
					</p>
				</div>
				<Link className="button button--primary button--large" to={playUrl(setup)}>
					Start
				</Link>
			</div>
		</section>
	);
}
