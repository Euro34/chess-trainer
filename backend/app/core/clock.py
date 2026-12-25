"""The current time as a dependency, so that tests can control it."""

from collections.abc import Callable
from datetime import UTC, datetime

type Clock = Callable[[], datetime]


def get_clock() -> Clock:
	"""The current time in UTC. Tests replace this dependency to control time."""
	return lambda: datetime.now(UTC)
