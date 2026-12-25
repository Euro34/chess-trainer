import { formatRelative } from "../../shared/ui/time";
import type { Rating } from "./api";

const WIDTH = 240;
const HEIGHT = 56;
/** Room for the round end mark at the edges. */
const PADDING = 6;
/** A flat stretch of games should look flat: never zoom in further than this many points. */
const MIN_RANGE = 100;
const PERCENT = 100;

/** The rating before the first shown game, then after each one. */
function points(rating: Rating): { rating: number; title: string }[] {
	const all = rating.history.map((point) => ({
		rating: point.rating,
		title: `${String(point.rating)} after a game that scored ${String(
			Math.round(point.score * PERCENT),
		)} of 100, ${formatRelative(new Date(point.completed_at))}`,
	}));
	return rating.games === rating.history.length
		? [{ rating: rating.start_rating, title: `Start: ${String(rating.start_rating)}` }, ...all]
		: all;
}

/** A small line of the latest ratings. The numbers beside it say what the line cannot. */
export function RatingHistory({ rating, label }: { rating: Rating; label: string }) {
	const shown = points(rating);
	const values = shown.map((point) => point.rating);
	const low = Math.min(...values);
	const high = Math.max(...values);
	const range = Math.max(MIN_RANGE, high - low);
	const middle = (low + high) / 2;
	const step = (WIDTH - 2 * PADDING) / Math.max(1, shown.length - 1);
	const x = (index: number) => PADDING + index * step;
	const y = (value: number) => HEIGHT / 2 - ((value - middle) / range) * (HEIGHT - 2 * PADDING);
	const last = values.length - 1;
	return (
		<svg
			className="rating-history"
			viewBox={`0 0 ${String(WIDTH)} ${String(HEIGHT)}`}
			role="img"
			aria-label={`${label}: the last ${String(rating.history.length)} rated games, between ${String(low)} and ${String(high)}, now ${String(rating.rating)}`}
		>
			<polyline
				className="rating-history__line"
				points={values
					.map((value, index) => `${String(x(index))},${String(y(value))}`)
					.join(" ")}
			/>
			<circle className="rating-history__end" cx={x(last)} cy={y(rating.rating)} r="4" />
			{shown.map((point, index) => (
				<rect
					key={index}
					className="rating-history__target"
					x={x(index) - step / 2}
					y="0"
					width={step}
					height={HEIGHT}
				>
					<title>{point.title}</title>
				</rect>
			))}
		</svg>
	);
}
