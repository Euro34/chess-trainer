import type { MoveOut, OpeningRef } from "../api";
import { OpeningCourse } from "../CourseLink";
import { plyInWords } from "../sideLabel";
import type { PlayState } from "./playState";
import { costInWords } from "./playText";

interface DepartureProps {
	who: string;
	move: MoveOut;
	ply: number;
	cost: number | null;
	children?: React.ReactNode;
}

function Departure({ who, move, ply, cost, children }: DepartureProps) {
	return (
		<li>
			<p>
				{who} left your courses with <strong>{move.san}</strong> ({plyInWords(ply)}).{" "}
				{costInWords(cost)} {children}
			</p>
		</li>
	);
}

function Known({ opening }: { opening: OpeningRef }) {
	return (
		<>
			It is known as <strong>{opening.name}</strong>.
		</>
	);
}

/** Told only at the end, so nothing interrupts the game: who left the courses, and how. */
export function GameSummary({ state }: { state: PlayState }) {
	const { leftWith, surprise } = state;
	if (!leftWith && !surprise) {
		return null;
	}
	return (
		<article className="explain-card">
			<h3 className="explain-card__title">Where the game left your courses</h3>
			<ul className="departures">
				{leftWith && (
					<Departure
						who="You"
						move={leftWith.move}
						ply={leftWith.ply}
						cost={leftWith.loss}
					>
						Your courses play{" "}
						<strong>{leftWith.instead.map((move) => move.san).join(" or ")}</strong>.
					</Departure>
				)}
				{surprise && (
					<Departure
						who="Your opponent"
						move={surprise.move}
						ply={surprise.ply}
						cost={surprise.loss_cp}
					>
						The engine chose it.{" "}
						{surprise.opening && <Known opening={surprise.opening} />}
					</Departure>
				)}
			</ul>
			{state.opening && <OpeningCourse opening={state.opening} />}
		</article>
	);
}
