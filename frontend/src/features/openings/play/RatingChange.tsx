import type { UseQueryResult } from "@tanstack/react-query";

import type { RatedGameResult } from "../api";
import { SIDE_NAMES } from "../sideLabel";
import type { Game } from "./playSetup";

const PERCENT = 100;

function signed(points: number): string {
	return points > 0 ? `+${String(points)}` : points === 0 ? "±0" : `−${String(-points)}`;
}

interface RatingChangeProps {
	side: Game["side"];
	query: UseQueryResult<RatedGameResult>;
}

/** What a rated game did to the rating, and why. */
export function RatingChange({ side, query }: RatingChangeProps) {
	if (query.isError) {
		return (
			<p className="save-status save-status--error" role="alert">
				The rating could not be saved.{" "}
				<button
					type="button"
					className="button button--small"
					onClick={() => {
						void query.refetch();
					}}
				>
					Try again
				</button>
			</p>
		);
	}
	if (!query.data) {
		return (
			<p className="save-status" role="status">
				Working out your rating…
			</p>
		);
	}
	const { rated, rating_before: before, rating_after: after, score } = query.data;
	if (!rated || before === null || after === null || score === null) {
		return (
			<p className="save-status" role="status">
				This game was not rated: the engine could not judge every move. Your rating stays as
				it was.
			</p>
		);
	}
	const change = after - before;
	const tone = change > 0 ? "up" : change < 0 ? "down" : "same";
	return (
		<div className={`rating-change rating-change--${tone}`}>
			<p className="rating-change__label">Rating as {SIDE_NAMES[side]}</p>
			<p className="rating-change__value">
				<strong>{after}</strong> <span>{signed(change)}</span>
			</p>
			<p className="muted">
				This game scored {Math.round(score * PERCENT)} of {PERCENT}: moves outside theory
				cost points by the winning chances they lose. A number for training here, not
				comparable with Chess.com or Lichess.
			</p>
		</div>
	);
}
