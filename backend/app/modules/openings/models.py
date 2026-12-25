"""Tables of the openings module: user data only, never content."""

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class BlockedReply(Base):
	"""A move or an opening that the bot of the random opening player must not play."""

	__tablename__ = "blocked_replies"

	id: Mapped[int] = mapped_column(primary_key=True)
	# The user's side in the games it applies to.
	side: Mapped[str] = mapped_column(String(5))
	# One reply: the position, the move, and the moves (UCI) that led there, to show it.
	moves: Mapped[str] = mapped_column(Text)
	position_key: Mapped[str | None] = mapped_column(String(100))
	uci: Mapped[str | None] = mapped_column(String(5))
	# Or a whole opening, by its name in the opening table.
	opening: Mapped[str | None] = mapped_column(String(200))
