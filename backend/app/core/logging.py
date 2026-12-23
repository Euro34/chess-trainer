"""Logging setup shared by the whole backend."""

import logging

LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configure_logging(level: str) -> None:
	"""Configure the root logger once; uvicorn keeps its own access log handlers."""
	logging.basicConfig(level=level.upper(), format=LOG_FORMAT, force=True)
