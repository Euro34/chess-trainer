"""Access to a UCI chess engine. Knows nothing about FastAPI, the database or training modules."""

import logging
from dataclasses import dataclass

import chess.engine

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class EngineInfo:
	"""What the engine reported about itself during the UCI handshake."""

	name: str


def probe_engine(path: str, timeout_seconds: float) -> EngineInfo | None:
	"""Start the engine once to confirm it speaks UCI. Returns None when it is unavailable."""
	try:
		engine = chess.engine.SimpleEngine.popen_uci(path, timeout=timeout_seconds)
	except (OSError, chess.engine.EngineError, TimeoutError) as error:
		logger.warning("Engine at %s is unavailable: %s", path, error)
		return None
	try:
		return EngineInfo(name=engine.id.get("name", "unknown UCI engine"))
	finally:
		engine.quit()
