"""The bot of the random opening player: which move it answers with.

Usually it follows a random line of the user's courses. In some games it sets a trap that real
players fall for, or it blunders and has to be punished. Moves the user has blocked are never
played: then the opening table decides, and at last the engine.
"""

import chess

from .content.validator import Course, Line
from .play_game import Game, PlayContext, engine_losses
from .play_questions import quiz_choices
from .play_schemas import PlayedLine, PlayProgress, SurpriseFrequency, SurpriseKind
from .verdicts import line_preference, move_out

# The share of games with a surprise (at most one per game).
SURPRISE_RATES: dict[SurpriseFrequency, float] = {
	"never": 0.0,
	"sometimes": 0.25,
	"often": 0.5,
	"always": 1.0,
}
# The bot never blunders on its first move, so there is an opening to recognise.
FIRST_BLUNDER_TURN = 2
# How many candidate blunders are checked with a full search before giving up.
BLUNDER_CHECKS = 3


class OpponentBot:
	"""Chooses the bot's moves. The same game always gets the same answer."""

	def __init__(self, context: PlayContext) -> None:
		self._analyzer = context.analyzer
		self._rules = context.rules
		self._theory = context.theory
		self._traps = context.catalog.traps

	def advance(self, game: Game) -> PlayProgress:
		"""The bot's turn: it moves, or the game is over."""
		if game.board.is_game_over():
			return self._progress(game, None)
		if (ended := self.finished_line(game)) is not None:
			course, line = ended
			played = PlayedLine(
				course_id=course.file.id,
				course_name=course.file.name,
				line_id=line.file.id,
				line_name=line.file.name,
			)
			finished = self._progress(game, None)
			return finished.model_copy(
				update={"line": played, "quiz": quiz_choices(game, line.file.quiz)}
			)
		return self._progress(game, self._reply(game))

	def finished_line(self, game: Game) -> tuple[Course, Line] | None:
		"""The course line that ends in this position, if the bot has nothing more to play."""
		if self._trap_move(game) is not None:
			return None
		chosen = self._course_line(game)
		if chosen is None or chosen[2] < len(chosen[1].played):
			return None
		return chosen[0], chosen[1]

	# --- choosing --------------------------------------------------------------------------

	def _reply(self, game: Game) -> chess.Move | None:
		if (trap_move := self._trap_move(game)) is not None:
			return trap_move
		chosen = self._course_line(game)
		if chosen is not None:
			_, line, line_ply = chosen
			# The last chance to blunder in this line, if no bot move follows the next one.
			last_turn = line_ply + 2 >= len(line.played)
			return self._blunder(game, last_turn=last_turn) or line.played[line_ply].move
		# After a trap or a blunder the user's answers count, not the opening's name.
		surprised = game.trap is not None or game.blunder_ply is not None
		reply = None if surprised else self._table_reply(game)
		if reply is None and game.followups < self._rules.followup_moves:
			reply = self._engine_reply(game)
		return reply

	def _course_line(self, game: Game) -> tuple[Course, Line, int] | None:
		"""The line the bot follows from here, and how many of its moves have been played.

		The course is chosen first, then one of its lines, so that large courses do not come
		up more often than small ones. A line that ends here can be chosen too.
		"""
		if game.left_ply is not None:
			return None
		options: list[tuple[Course, list[tuple[Line, int]]]] = []
		for course, node in self._theory.book(game.side, game.key):
			unique = {found.line_id: found.next_ply - 1 for found in node.occurrences}
			lines = [
				(course.lines[line_id], unique[line_id])
				for line_id in sorted(unique, key=lambda item: line_preference(course, item))
			]
			allowed = [
				(line, ply)
				for line, ply in lines
				if ply >= len(line.played)
				or not self._theory.is_blocked(game, line.played[ply].move)
			]
			if allowed:
				options.append((course, allowed))
		if not options:
			return None
		rng = game.rng("line")
		course, allowed = rng.choice(options)
		return course, *rng.choice(allowed)

	def _table_reply(self, game: Game) -> chess.Move | None:
		"""A random listed move the engine finds sound (any listed move without the engine)."""
		known = [
			move
			for move in self._theory.table_moves(game.board)
			if not self._theory.is_blocked(game, move)
		]
		if not known:
			return None
		losses = engine_losses(self._analyzer, game.board, self._rules.engine_candidates)
		sound = [
			move
			for move in known
			if not losses or (move in losses and losses[move] <= self._rules.playable_loss_cp)
		]
		return game.rng("table").choice(sound) if sound else None

	def _engine_reply(self, game: Game) -> chess.Move | None:
		"""The engine's best move that is not blocked."""
		evaluation = self._analyzer.evaluate(game.board) if self._analyzer else None
		if evaluation is None or evaluation.best_move is None:
			return None
		if not self._theory.is_blocked(game, evaluation.best_move):
			return evaluation.best_move
		losses = engine_losses(self._analyzer, game.board, self._rules.engine_candidates)
		return next((move for move in losses if not self._theory.is_blocked(game, move)), None)

	# --- surprises -------------------------------------------------------------------------

	def _planned_surprise(self, game: Game) -> tuple[SurpriseKind, int] | None:
		"""What this game has in store, and from which turn on the bot may blunder."""
		plan = game.seeded("surprise")
		if plan.random() >= SURPRISE_RATES[game.surprise]:
			return None
		if plan.random() < self._rules.trap_share:
			# The user may still steer into a trap, so a blunder waits as long as it can.
			return "trap", self._rules.surprise_latest_turn
		return "blunder", plan.randint(FIRST_BLUNDER_TURN, self._rules.surprise_latest_turn)

	def _trap_move(self, game: Game) -> chess.Move | None:
		"""The next move towards a trap, if this game has one. Good traps come up more often."""
		planned = self._planned_surprise(game)
		if planned is None or planned[0] != "trap":
			return None
		if game.trap is not None or game.blunder_ply is not None:
			return None
		moves: list[chess.Move] = []
		weights: list[float] = []
		for trap, move in self._traps.next_moves(game.side, game.key):
			if not self._theory.is_blocked(game, move):
				moves.append(move)
				weights.append(trap.file.fall_share)
		return game.rng("trap").choices(moves, weights)[0] if moves else None

	def _blunder(self, game: Game, *, last_turn: bool) -> chess.Move | None:
		"""A move that can be punished, if one is planned (or no trap came up) and due now."""
		planned = self._planned_surprise(game)
		turn = game.board.fullmove_number
		if planned is None or game.trap is not None or turn < FIRST_BLUNDER_TURN:
			return None
		if turn < planned[1] and not last_turn:
			return None
		every_move = game.board.legal_moves.count()
		candidates = [
			move
			for move, loss in engine_losses(self._analyzer, game.board, every_move).items()
			if self._is_blunder(loss)
			and not self._theory.is_blocked(game, move)
			and self._theory.step(game, move).blunder_ply is not None
		]
		game.rng("blunder").shuffle(candidates)
		return next(
			(move for move in candidates[:BLUNDER_CHECKS] if self._confirm(game, move)), None
		)

	def _is_blunder(self, loss_cp: int) -> bool:
		return self._rules.blunder_min_loss_cp <= loss_cp <= self._rules.blunder_max_loss_cp

	def _confirm(self, game: Game, move: chess.Move) -> bool:
		"""Look at one move alone: a search over all moves at once is a shallow one."""
		assessment = self._analyzer.assess(game.board, move) if self._analyzer else None
		return assessment is not None and self._is_blunder(assessment.loss_cp)

	def _progress(self, game: Game, reply: chess.Move | None) -> PlayProgress:
		"""The bot's reply; without one the game is over."""
		after = self._theory.step(game, reply) if reply else game
		return PlayProgress(
			opponent_reply=move_out(game.board, reply) if reply else None,
			finished=reply is None or after.board.is_game_over(),
			opening=self._theory.opening_so_far(after.side, after.board),
			line=None,
			quiz=None,
		)
