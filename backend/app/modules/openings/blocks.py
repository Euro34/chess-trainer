"""The user's list of replies the bot must not play."""

import chess
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.chess_core.positions import position_key
from app.core.errors import AppError

from .content.catalog import Catalog
from .models import BlockedReply
from .play_schemas import MAX_BLOCKS, BlockOut, BlockRequest
from .schemas import MoveOut, Side
from .verdicts import (
	HTTP_CONFLICT,
	HTTP_NOT_FOUND,
	HTTP_UNPROCESSABLE,
	SIDE_COLORS,
	move_out,
	parse_uci_move,
)

# How many names a search returns.
MAX_FOUND_NAMES = 20


class BlockRepository:
	"""Queries and writes on blocked replies, within one session."""

	def __init__(self, session: Session) -> None:
		self._session = session

	def all(self) -> list[BlockedReply]:
		"""Every block, oldest first."""
		return list(self._session.scalars(select(BlockedReply).order_by(BlockedReply.id)))

	def add(self, block: BlockedReply) -> None:
		"""Store a block."""
		self._session.add(block)
		self._session.commit()

	def delete(self, block_id: int) -> bool:
		"""Remove a block; False if there is none with this id."""
		block = self._session.get(BlockedReply, block_id)
		if block is None:
			return False
		self._session.delete(block)
		self._session.commit()
		return True


class BlockList:
	"""Adds, lists and removes blocks, checked against the chess rules and the opening table."""

	def __init__(self, repository: BlockRepository, catalog: Catalog) -> None:
		self._repo = repository
		self._names = catalog.opening_names

	def blocks(self) -> list[BlockOut]:
		"""Every block, oldest first."""
		return [_block_out(block) for block in self._repo.all()]

	def add(self, request: BlockRequest) -> BlockOut:
		"""Block a reply or an opening. Blocking it again changes nothing."""
		new = self._opening(request) if request.opening else self._reply(request)
		existing = [block for block in self._repo.all() if block.side == request.side]
		for block in existing:
			if _target(block) == _target(new):
				return _block_out(block)
		if len(existing) >= MAX_BLOCKS:
			raise AppError(HTTP_CONFLICT, "too_many_blocks", "The list of blocked replies is full.")
		self._repo.add(new)
		return _block_out(new)

	def remove(self, block_id: int) -> None:
		"""Allow a reply or an opening again."""
		if not self._repo.delete(block_id):
			raise AppError(HTTP_NOT_FOUND, "block_not_found", "This reply is not blocked.")

	def search_openings(self, text: str) -> list[str]:
		"""Names in the opening table that can be blocked."""
		return self._names.search(text, MAX_FOUND_NAMES)

	def _opening(self, request: BlockRequest) -> BlockedReply:
		if request.opening is None or not self._names.is_name(request.opening):
			raise AppError(HTTP_NOT_FOUND, "opening_not_found", "No opening has this name.")
		return BlockedReply(side=request.side, moves="", opening=request.opening)

	@staticmethod
	def _reply(request: BlockRequest) -> BlockedReply:
		if request.move is None:
			raise AppError(
				HTTP_UNPROCESSABLE, "nothing_to_block", "Name a reply or an opening to block."
			)
		board = chess.Board()
		for ply, uci in enumerate(request.moves, start=1):
			board.push(parse_uci_move(board, uci, ply))
		if board.turn == SIDE_COLORS[request.side]:
			raise AppError(HTTP_CONFLICT, "wrong_turn", "Only the bot's replies can be blocked.")
		move = parse_uci_move(board, request.move, len(request.moves) + 1)
		return BlockedReply(
			side=request.side,
			moves=" ".join(request.moves),
			position_key=position_key(board),
			uci=move.uci(),
		)


def _target(block: BlockedReply) -> tuple[str | None, str | None, str | None]:
	return block.position_key, block.uci, block.opening


def _block_out(block: BlockedReply) -> BlockOut:
	board = chess.Board()
	moves: list[MoveOut] = []
	for uci in block.moves.split():
		move = chess.Move.from_uci(uci)
		moves.append(move_out(board, move))
		board.push(move)
	side: Side = "white" if block.side == "white" else "black"
	return BlockOut(
		id=block.id,
		side=side,
		moves=moves,
		move=move_out(board, chess.Move.from_uci(block.uci)) if block.uci else None,
		position_key=block.position_key,
		opening=block.opening,
	)
