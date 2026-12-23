"""Build the My Games report from stored games and what the openings module says about them."""

from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from statistics import fmean

import chess

from app.chess_core.positions import position_key
from app.modules.openings.game_lookup import CourseTrace, GameOpening, Mover

from .models import GameMistake, ImportedGame
from .schemas import (
	CourseFollowOut,
	CourseMoveGroupOut,
	CourseRefOut,
	EvalStatsOut,
	GameMoveOut,
	GameRowOut,
	OpeningRefOut,
	OpeningRowOut,
	RepeatedMistakeOut,
	ResultStatsOut,
	TrainSuggestionOut,
)
from .source import Color, as_result, as_time_class
from .stats import GameOutcome, ResultStats, result_stats

UNNAMED = "Unnamed"
FAMILY_SEPARATOR = ":"
# A pattern has to show up in at least this many games to be suggested or called repeated.
MIN_REPEATS = 2
MAX_SUGGESTIONS = 3
MAX_LISTED_OPENINGS = 3
MAX_LISTED_MISTAKES = 10
CENTIPAWNS_PER_PAWN = 100
SIDE_NAMES: dict[str, str] = {"white": "White", "black": "Black"}


@dataclass(frozen=True)
class GameFacts:
	"""A stored game plus its opening name and course traces (worked out from content)."""

	game: ImportedGame
	opening: GameOpening | None
	family: str
	variation: str | None
	traces: tuple[CourseTrace, ...]

	@property
	def color(self) -> Color:
		"""My colour in this game."""
		return "white" if self.game.my_color == "white" else "black"


def split_name(name: str | None) -> tuple[str, str | None]:
	"""'Italian Game: Giuoco Piano' -> ('Italian Game', 'Giuoco Piano'); no name -> Unnamed."""
	if not name:
		return UNNAMED, None
	family, separator, variation = name.partition(FAMILY_SEPARATOR)
	return family.strip(), variation.strip() if separator and variation.strip() else None


def stats_out(facts: Sequence[GameFacts], min_games: int) -> ResultStatsOut:
	"""Result statistics of these games."""
	return _stats_out(_stats(facts, min_games))


def _stats(facts: Sequence[GameFacts], min_games: int) -> ResultStats:
	outcomes = [
		GameOutcome(item.game.result, item.game.my_rating, item.game.opponent_rating)
		for item in facts
	]
	return result_stats(outcomes, min_games)


def _stats_out(stats: ResultStats) -> ResultStatsOut:
	return ResultStatsOut.model_validate(stats, from_attributes=True)


def eval_stats(facts: Sequence[GameFacts]) -> EvalStatsOut:
	"""Average evaluation after move 10 over checked games; mates are counted apart.

	A checked game that was already over by then (e.g. mated) has no evaluation; its result
	says enough.
	"""
	checked = [item.game for item in facts if item.game.analysed_nodes is not None]
	plain = [
		game.eval_cp for game in checked if game.eval_mate is None and game.eval_cp is not None
	]
	return EvalStatsOut(
		checked=len(checked),
		average_cp=fmean(plain) if plain else None,
		averaged_games=len(plain),
		mates_for_me=sum(1 for game in checked if (game.eval_mate or 0) > 0),
		mates_against_me=sum(1 for game in checked if (game.eval_mate or 0) < 0),
	)


def opening_rows(facts: Sequence[GameFacts], min_games: int) -> list[OpeningRowOut]:
	"""One row per colour and family, each with its variations; most played first."""
	families: dict[tuple[Color, str], list[GameFacts]] = defaultdict(list)
	for item in facts:
		families[(item.color, item.family)].append(item)
	rows = [
		opening_row(group, color, family, None, min_games, with_variations=True)
		for (color, family), group in families.items()
	]
	return sorted(rows, key=lambda row: (-row.stats.games, row.color, row.family))


def opening_row(
	facts: Sequence[GameFacts],
	color: Color,
	family: str,
	variation: str | None,
	min_games: int,
	*,
	with_variations: bool,
) -> OpeningRowOut:
	"""The statistics row of a group of games."""
	variations: list[OpeningRowOut] = []
	if with_variations:
		by_variation: dict[str | None, list[GameFacts]] = defaultdict(list)
		for item in facts:
			by_variation[item.variation].append(item)
		variations = sorted(
			(
				opening_row(group, color, family, name, min_games, with_variations=False)
				for name, group in by_variation.items()
			),
			key=lambda row: (-row.stats.games, row.variation or ""),
		)
	return OpeningRowOut(
		color=color,
		family=family,
		variation=variation,
		eco_codes=sorted({item.opening.eco for item in facts if item.opening}),
		stats=stats_out(facts, min_games),
		evaluation=eval_stats(facts),
		variations=variations,
	)


type CourseLinks = dict[tuple[Color, str], CourseRefOut]


def link_courses(rows: Sequence[OpeningRowOut], courses: CourseLinks) -> list[OpeningRowOut]:
	"""Attach our course for each row's colour and family (variations share the family's)."""
	out = []
	for row in rows:
		course = courses.get((row.color, row.family))
		variations = [
			variation.model_copy(update={"course": course}) for variation in row.variations
		]
		out.append(row.model_copy(update={"course": course, "variations": variations}))
	return out


def full_name(family: str, variation: str | None) -> str | None:
	"""The opening name split_name came from; None for unnamed games."""
	if family == UNNAMED:
		return None
	return f"{family}{FAMILY_SEPARATOR} {variation}" if variation else family


def add_previews(
	rows: Sequence[OpeningRowOut], fen_of: Callable[[str], str | None]
) -> list[OpeningRowOut]:
	"""Attach the position each row's name describes, for a board preview."""

	def preview(row: OpeningRowOut) -> str | None:
		name = full_name(row.family, row.variation)
		return fen_of(name) if name else None

	return [
		row.model_copy(
			update={
				"preview_fen": preview(row),
				"variations": add_previews(row.variations, fen_of),
			}
		)
		for row in rows
	]


def labelled(rows: Iterable[OpeningRowOut], label: str) -> list[OpeningRefOut]:
	"""Family rows with this label, the clearest first (furthest interval from 0)."""
	chosen = [row for row in rows if row.stats.label == label]

	def distance(row: OpeningRowOut) -> float:
		interval = row.stats.performance.interval
		if interval is None:
			return 0.0
		return interval.low if label == "strong" else -interval.high

	chosen.sort(key=distance, reverse=True)
	return [
		OpeningRefOut(color=row.color, family=row.family, stats=row.stats)
		for row in chosen[:MAX_LISTED_OPENINGS]
	]


def repeated_mistakes(mistakes: Sequence[GameMistake]) -> list[RepeatedMistakeOut]:
	"""Mistakes grouped by position and move, the most repeated first."""
	return [group for group, _ in _mistake_groups(mistakes)][:MAX_LISTED_MISTAKES]


def _mistake_groups(
	mistakes: Sequence[GameMistake],
) -> list[tuple[RepeatedMistakeOut, list[int]]]:
	"""Each group with the ids of its games, the most repeated first."""
	groups: dict[tuple[str, str], list[GameMistake]] = defaultdict(list)
	for mistake in mistakes:
		groups[(mistake.position_key, mistake.uci)].append(mistake)
	out: list[tuple[RepeatedMistakeOut, list[int]]] = []
	for group in groups.values():
		first = group[0]
		game_ids = sorted({mistake.game_id for mistake in group})
		best = (
			GameMoveOut(uci=first.best_uci, san=first.best_san)
			if first.best_uci and first.best_san
			else None
		)
		summary = RepeatedMistakeOut(
			fen=first.fen_before,
			ply=min(mistake.ply for mistake in group),
			played=GameMoveOut(uci=first.uci, san=first.san),
			best=best,
			count=len(game_ids),
			average_loss_cp=fmean(mistake.loss_cp for mistake in group),
		)
		out.append((summary, game_ids))
	out.sort(key=lambda item: (-item[0].count, -item[0].average_loss_cp, item[0].ply))
	return out


def course_follow(facts: Sequence[GameFacts]) -> list[CourseFollowOut]:
	"""Per course: games that reached it and how each one went."""
	traces: dict[str, list[CourseTrace]] = defaultdict(list)
	for item in facts:
		for trace in item.traces:
			traces[trace.course_id].append(trace)
	return [
		CourseFollowOut(
			course_id=course_id,
			course_name=group[0].course_name,
			entered=len(group),
			left_by_me=sum(1 for trace in group if trace.left_by == "me"),
			left_by_opponent=sum(1 for trace in group if trace.left_by == "opponent"),
			reached_line_end=sum(1 for trace in group if trace.outcome == "line_end"),
			ended_in_course=sum(1 for trace in group if trace.outcome == "game_end"),
		)
		for course_id, group in sorted(traces.items())
	]


def course_moves(facts: Sequence[GameFacts], mover: Mover) -> list[CourseMoveGroupOut]:
	"""Where games left a course by `mover`'s move, grouped by course, position and move."""
	groups: dict[tuple[str, str, str], list[CourseMoveGroupOut]] = defaultdict(list)
	for item in facts:
		for trace in item.traces:
			if trace.left_by != mover or not trace.fen_before or not trace.played:
				continue
			if trace.left_ply is None:
				continue
			key = position_key(chess.Board(trace.fen_before))
			groups[(trace.course_id, key, trace.played.uci)].append(
				CourseMoveGroupOut(
					course_id=trace.course_id,
					course_name=trace.course_name,
					line_id=trace.line_id,
					fen=trace.fen_before,
					ply=trace.left_ply,
					played=GameMoveOut(uci=trace.played.uci, san=trace.played.san),
					course_moves=[
						GameMoveOut(uci=move.uci, san=move.san) for move in trace.course_moves
					],
					count=1,
				)
			)
	out = [group[0].model_copy(update={"count": len(group)}) for group in groups.values()]
	out.sort(key=lambda item: (-item.count, item.ply, item.played.san))
	return out


def game_rows(facts: Sequence[GameFacts]) -> list[GameRowOut]:
	"""Games newest first."""
	ordered = sorted(facts, key=lambda item: item.game.end_time, reverse=True)
	return [
		GameRowOut(
			url=item.game.url,
			end_time=item.game.end_time,
			opponent=item.game.opponent,
			opponent_rating=item.game.opponent_rating,
			my_rating=item.game.my_rating,
			result=as_result(item.game.result),
			termination=item.game.termination,
			time_class=as_time_class(item.game.time_class),
			opening=item.opening.name if item.opening else None,
			checked=item.game.analysed_nodes is not None,
			eval_cp=item.game.eval_cp,
			eval_mate=item.game.eval_mate,
		)
		for item in ordered
	]


def train_next(
	facts: Sequence[GameFacts], rows: Sequence[OpeningRowOut], mistakes: Sequence[GameMistake]
) -> list[TrainSuggestionOut]:
	"""Up to three suggestions with their reasons: a mix of kinds, most games affected first."""
	candidates: list[tuple[int, TrainSuggestionOut]] = []
	for color in ("white", "black"):
		side = [item for item in facts if item.color == color]
		for group in course_moves(side, "me"):
			if group.count < MIN_REPEATS:
				continue
			expected = " or ".join(move.san for move in group.course_moves)
			candidates.append(
				(
					group.count,
					TrainSuggestionOut(
						kind="deviation",
						title=f"{group.course_name}: {_ply_words(group.ply)}",
						reason=(
							f"In {group.count} games you played "
							f"{_move_text(group.ply, group.played.san)} where the course plays "
							f"{expected}."
						),
						color=color,
						family=None,
						course_id=group.course_id,
						line_id=group.line_id,
						fen=group.fen,
					),
				)
			)
	for row in rows:
		if row.stats.label != "needs_work":
			continue
		course = _course_for(facts, row.color, row.family)
		interval = row.stats.performance.interval
		assert interval is not None
		candidates.append(
			(
				row.stats.games,
				TrainSuggestionOut(
					kind="needs_work",
					title=f"{row.family} as {SIDE_NAMES[row.color]}",
					reason=(
						f"Over {row.stats.games} games you scored below what the ratings predict "
						f"(95% interval {interval.low:+.2f} to {interval.high:+.2f} "
						"points per game)."
					),
					color=row.color,
					family=row.family,
					course_id=course,
					line_id=None,
					fen=None,
				),
			)
		)
	by_game = {item.game.id: item for item in facts}
	for mistake, game_ids in _mistake_groups(mistakes):
		if mistake.count < MIN_REPEATS:
			continue
		first = by_game[game_ids[0]]
		best = f" The engine preferred {mistake.best.san}." if mistake.best else ""
		candidates.append(
			(
				mistake.count,
				TrainSuggestionOut(
					kind="mistake",
					title=f"Rethink {_move_text(mistake.ply, mistake.played.san)}",
					reason=(
						f"You played it in {mistake.count} games and it lost about "
						f"{mistake.average_loss_cp / CENTIPAWNS_PER_PAWN:.1f} pawns on average."
						f"{best}"
					),
					color=first.color,
					family=first.family,
					course_id=None,
					line_id=None,
					fen=mistake.fen,
				),
			)
		)
	return _pick(candidates)


def _pick(candidates: list[tuple[int, TrainSuggestionOut]]) -> list[TrainSuggestionOut]:
	"""The most frequent suggestion of each kind first, then the rest by games affected."""
	ordered = sorted(candidates, key=lambda candidate: -candidate[0])
	firsts: list[tuple[int, TrainSuggestionOut]] = []
	for candidate in ordered:
		if all(chosen[1].kind != candidate[1].kind for chosen in firsts):
			firsts.append(candidate)
	rest = [candidate for candidate in ordered if candidate not in firsts]
	chosen = sorted(firsts, key=lambda candidate: -candidate[0]) + rest
	return [suggestion for _, suggestion in chosen[:MAX_SUGGESTIONS]]


def _course_for(facts: Sequence[GameFacts], color: Color, family: str) -> str | None:
	"""The course most of these games reached, if any."""
	counts: dict[str, int] = defaultdict(int)
	for item in facts:
		if item.color == color and item.family == family:
			for trace in item.traces:
				counts[trace.course_id] += 1
	return max(counts, key=lambda course_id: counts[course_id]) if counts else None


def _ply_words(ply: int) -> str:
	"""A ply in words, e.g. "Black's move 5" (the app does not use move-number dots)."""
	side = "White" if ply % 2 == 1 else "Black"
	return f"{side}'s move {(ply + 1) // 2}"


def _move_text(ply: int, san: str) -> str:
	"""'Nf6 (Black's move 5)'."""
	return f"{san} ({_ply_words(ply)})"
