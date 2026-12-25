import { useQuery } from "@tanstack/react-query";

import { useRefreshProgress } from "../../progress/api";
import { type MoveOut, ratePlay, reviewPlay } from "../api";
import type { Game } from "./playSetup";

/**
 * What the server says about a finished game: the review and, in a rated game, the new rating.
 * Both start as soon as the game is over, while the user is still answering the questions.
 * The server rates a game only once, so asking again is safe.
 */
export function useFinishedGame(
	game: Game,
	startRating: number,
	moves: readonly MoveOut[],
	finished: boolean,
) {
	const refreshProgress = useRefreshProgress();
	const position = { ...game, moves: moves.map((move) => move.uci) };
	const review = useQuery({
		queryKey: ["play-review", game.seed],
		queryFn: () => reviewPlay(position),
		enabled: finished,
		staleTime: Infinity,
	});
	const rating = useQuery({
		queryKey: ["play-rating", game.seed],
		queryFn: async () => {
			const result = await ratePlay({ ...position, start_rating: startRating });
			await refreshProgress();
			return result;
		},
		// After the review, so the engine's answers are already there.
		enabled: finished && game.mode === "rated" && review.isSuccess,
		staleTime: Infinity,
	});
	return { review, rating };
}
