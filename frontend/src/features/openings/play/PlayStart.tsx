import { useState } from "react";
import { Link } from "react-router";

import { ChessBoard } from "../../../shared/board/ChessBoard";
import { replayUci } from "../../../shared/board/chess";
import { useOpeningRatings } from "../../progress/api";
import { SIDE_NAMES } from "../sideLabel";
import { BlockedReplies } from "./BlockedReplies";
import {
	DEFAULT_SETUP,
	MODE_CHOICES,
	playUrl,
	SIDE_CHOICES,
	type SideChoice,
	START_RATINGS,
	SURPRISE_CHOICES,
} from "./playSetup";

const START_FEN = replayUci([]).fen();

interface ChoiceProps<T extends string | number> {
	legend: string;
	name: string;
	choices: readonly { value: T; label: string }[];
	selected: T;
	onSelect: (value: T) => void;
}

function Choice<T extends string | number>({
	legend,
	name,
	choices,
	selected,
	onSelect,
}: ChoiceProps<T>) {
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

const START_RATING_CHOICES = START_RATINGS.map((value) => ({ value, label: String(value) }));
const SIDES = ["white", "black"] as const;

interface RatingSetupProps {
	side: SideChoice;
	startRating: number;
	onSelect: (rating: number) => void;
}

/** The user's ratings; before the first rated game of a side, where it should begin. */
function RatingSetup({ side, startRating, onSelect }: RatingSetupProps) {
	const ratings = useOpeningRatings();
	const { data } = ratings;
	if (!data) {
		return ratings.isError ? <p role="alert">Your rating could not be loaded.</p> : null;
	}
	const played = SIDES.filter((name) => side === "random" || side === name);
	const isNew = played.some((name) => data[name] === undefined);
	return (
		<div className="play-start__rating">
			<p className="chip-row">
				{played.map((name) => (
					<span key={name} className="chip">
						{SIDE_NAMES[name]} <strong>{data[name]?.rating ?? "no rating yet"}</strong>
					</span>
				))}
			</p>
			{isNew && (
				<Choice
					legend="Start rating"
					name="play-start-rating"
					choices={START_RATING_CHOICES}
					selected={startRating}
					onSelect={onSelect}
				/>
			)}
			<p className="muted play-start__hint">
				{isNew && "A guess is enough: the first games move it quickly. "}
				The number is for training here and cannot be compared with Chess.com or Lichess.
			</p>
		</div>
	);
}

/** Set up a random opening right on the Openings page: mode, side, surprises, start. */
export function PlayStart() {
	const [setup, setSetup] = useState(DEFAULT_SETUP);
	const mode = MODE_CHOICES.find((choice) => choice.value === setup.mode);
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
						Play your openings from memory against a bot, then see every move checked.
					</p>
				</div>
				<div>
					<Choice
						legend="Mode"
						name="play-mode"
						choices={MODE_CHOICES}
						selected={setup.mode}
						onSelect={(value) => {
							setSetup({ ...setup, mode: value });
						}}
					/>
					<p className="muted play-start__hint" aria-live="polite">
						{mode?.description}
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
				{setup.mode === "rated" && (
					<RatingSetup
						side={setup.side}
						startRating={setup.startRating}
						onSelect={(startRating) => {
							setSetup({ ...setup, startRating });
						}}
					/>
				)}
				<div>
					<Choice
						legend="Traps and blunders"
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
				<BlockedReplies side={setup.side === "black" ? "black" : "white"} />
				<Link className="button button--primary button--large" to={playUrl(setup)}>
					Start
				</Link>
			</div>
		</section>
	);
}
