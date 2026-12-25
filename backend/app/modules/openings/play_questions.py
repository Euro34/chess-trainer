"""The questions after a random opening game: how it stands, why, how to go on."""

from typing import get_args

import chess

from .content.schema import Advantage, LineQuiz
from .play_game import Game, PlayContext, PlayRules
from .play_schemas import (
	AdvantagesGrade,
	EvaluationBand,
	EvaluationGrade,
	PlanGrade,
	PlayGradeRequest,
	PlayGradeResponse,
	PlayQuiz,
)
from .verdicts import SIDE_COLORS


def evaluation_band(score_cp: int, rules: PlayRules) -> EvaluationBand:
	"""The answer that fits a score from the user's side."""
	if abs(score_cp) <= rules.equal_cp:
		return "equal"
	if score_cp > 0:
		return "clearly_better" if score_cp > rules.clear_cp else "slightly_better"
	return "clearly_worse" if score_cp < -rules.clear_cp else "slightly_worse"


def accepted_bands(score_cp: int, rules: PlayRules) -> set[EvaluationBand]:
	"""Every answer that counts as right: near a limit, the bands on both sides of it."""
	tolerance = rules.band_tolerance_cp
	return {evaluation_band(score_cp + shift, rules) for shift in (-tolerance, 0, tolerance)}


def quiz_choices(game: Game, quiz: LineQuiz | None) -> PlayQuiz | None:
	"""What the user can choose from, if the line has written questions."""
	if quiz is None:
		return None
	return PlayQuiz(advantages=list(get_args(Advantage)), plans=_plan_options(game, quiz))


def _plan_options(game: Game, quiz: LineQuiz) -> list[str]:
	"""The plans in the order shown, the same for every request of this game."""
	options = [quiz.plan.correct, *quiz.plan.wrong]
	game.rng("plans").shuffle(options)
	return options


class QuestionGrader:
	"""Grades the answers about the final position."""

	def __init__(self, context: PlayContext) -> None:
		self._analyzer = context.analyzer
		self._rules = context.rules
		self._present = context.present

	def grade(
		self, game: Game, quiz: LineQuiz | None, answers: PlayGradeRequest
	) -> PlayGradeResponse:
		"""Grade every part that was asked; `quiz` belongs to the line the game followed."""
		return PlayGradeResponse(
			evaluation=self._evaluation(game, answers.evaluation),
			advantages=self._advantages(quiz, answers.advantages),
			plan=self._plan(game, quiz, answers.plan),
		)

	def _evaluation(self, game: Game, answer: EvaluationBand) -> EvaluationGrade | None:
		if self._analyzer is None or game.board.is_game_over():
			return None
		evaluation = self._analyzer.evaluate(game.board)
		if evaluation is None:
			return None
		sign = 1 if SIDE_COLORS[game.side] == chess.WHITE else -1
		score = sign * evaluation.score_cp
		return EvaluationGrade(
			correct=answer in accepted_bands(score, self._rules),
			band=evaluation_band(score, self._rules),
			score_cp=score,
			mate=sign * evaluation.mate if evaluation.mate is not None else None,
		)

	def _advantages(
		self, quiz: LineQuiz | None, answers: list[Advantage] | None
	) -> AdvantagesGrade | None:
		if quiz is None:
			return None
		question = quiz.advantages
		chosen = list(dict.fromkeys(answers or []))
		missed = [item for item in question.correct if item not in chosen]
		# "none" cannot be chosen together with an arguable advantage, which is never wrong.
		if question.correct == ["none"] and chosen and set(chosen) <= set(question.arguable):
			missed = []
		wrong = [item for item in chosen if item not in (*question.correct, *question.arguable)]
		return AdvantagesGrade(
			correct=not missed and not wrong,
			found=[item for item in question.correct if item in chosen],
			missed=missed,
			arguable=[item for item in chosen if item in question.arguable],
			wrong=wrong,
			why=self._present.text(question.why),
		)

	def _plan(self, game: Game, quiz: LineQuiz | None, answer: int | None) -> PlanGrade | None:
		if quiz is None:
			return None
		right = _plan_options(game, quiz).index(quiz.plan.correct)
		return PlanGrade(
			correct=answer == right, answer=right, why=self._present.text(quiz.plan.why)
		)
