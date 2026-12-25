import { useQuery } from "@tanstack/react-query";

import { useRefreshProgress } from "../../progress/api";
import { type PlayPosition, ratePlay, reviewPlay } from "../api";

/**
 * What the server says about a finished game: the review and, in a rated game, the new rating.
 * Both start as soon as the game is over, while the user is still answering the questions.
 * The server rates a game only once, so asking again is safe.
 */
export function useFinishedGame(position: PlayPosition, startRating: number, finished: boolean) {
	const refreshProgress = useRefreshProgress();
	const review = useQuery({
		queryKey: ["play-review", position.seed],
		queryFn: () => reviewPlay(position),
		enabled: finished,
		staleTime: Infinity,
	});
	const rating = useQuery({
		queryKey: ["play-rating", position.seed],
		queryFn: async () => {
			const result = await ratePlay({ ...position, start_rating: startRating });
			await refreshProgress();
			return result;
		},
		// After the review, so the engine's answers are already there.
		enabled: finished && position.mode === "rated" && review.isSuccess,
		staleTime: Infinity,
	});
	return { review, rating };
}
