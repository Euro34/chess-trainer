"""Turning engine scores into winning chances, so that losses can be compared fairly.

Losing a pawn matters much in an equal position and little in a won one. Centipawns do not show
that; winning chances do. The curve is the one Lichess publishes for its accuracy figures
(https://lichess.org/page/accuracy), fitted to games of rated players.
"""

import math

WINNING_CHANCES_SLOPE = 0.00368208


def winning_chances(score_cp: int) -> float:
	"""The chance to win (0 to 1) for the side that `score_cp` is seen from."""
	return 1 / (1 + math.exp(-WINNING_CHANCES_SLOPE * score_cp))
