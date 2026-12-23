"""One background job at a time (an import or an engine check), with progress and cancel.

One job at a time keeps Chess.com requests serial and the engine to a single process.
"""

import itertools
import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Literal

from .source import SourceError
from .summaries import JobResult

logger = logging.getLogger(__name__)

JobKind = Literal["import", "analysis"]
JobStatus = Literal["running", "done", "cancelled", "failed"]


@dataclass(frozen=True)
class JobError:
	"""Why a job failed, in the API's error terms."""

	code: str
	message: str


@dataclass(frozen=True)
class JobState:
	"""A snapshot of a job. `result` holds the finished job's summary."""

	id: int
	kind: JobKind
	username: str
	status: JobStatus
	done: int
	total: int
	message: str
	started_at: datetime
	finished_at: datetime | None
	result: JobResult | None
	error: JobError | None


class JobContext:
	"""What a running job can see: whether it was cancelled, and a way to report progress."""

	def __init__(self, manager: JobManager, job_id: int) -> None:
		self._manager = manager
		self._job_id = job_id
		self._cancel = threading.Event()

	def cancelled(self) -> bool:
		"""True once someone asked the job to stop; the job checks between steps."""
		return self._cancel.is_set()

	def report(self, done: int, total: int, message: str) -> None:
		"""Publish progress."""
		self._manager._update(self._job_id, done=done, total=total, message=message)

	def _request_cancel(self) -> None:
		self._cancel.set()


type JobWork = Callable[[JobContext], JobResult]


class JobBusyError(Exception):
	"""Another job is still running."""


class JobManager:
	"""Starts jobs on a daemon thread and keeps the latest job's state."""

	def __init__(self, clock: Callable[[], datetime]) -> None:
		self._clock = clock
		self._lock = threading.Lock()
		self._ids = itertools.count(1)
		self._state: JobState | None = None
		self._context: JobContext | None = None
		self._thread: threading.Thread | None = None

	def start(self, kind: JobKind, username: str, work: JobWork) -> JobState:
		"""Start a job, or raise JobBusyError if one is running."""
		with self._lock:
			if self._state is not None and self._state.status == "running":
				raise JobBusyError
			job_id = next(self._ids)
			context = JobContext(self, job_id)
			self._state = JobState(
				id=job_id,
				kind=kind,
				username=username,
				status="running",
				done=0,
				total=0,
				message="Starting",
				started_at=self._clock(),
				finished_at=None,
				result=None,
				error=None,
			)
			self._context = context
			state = self._state
			self._thread = threading.Thread(
				target=self._run, args=(job_id, context, work), name=f"my-games-{kind}", daemon=True
			)
			self._thread.start()
			return state

	def current(self) -> JobState | None:
		"""The running job, or the last one that finished."""
		with self._lock:
			return self._state

	def get(self, job_id: int) -> JobState | None:
		"""The job with this id, if it is the current or last one."""
		with self._lock:
			return self._state if self._state and self._state.id == job_id else None

	def cancel(self, job_id: int) -> JobState | None:
		"""Ask a running job to stop. It stops at its next step."""
		with self._lock:
			if self._state is None or self._state.id != job_id or self._context is None:
				return None
			if self._state.status == "running":
				self._context._request_cancel()
				self._state = replace(self._state, message="Stopping")
			return self._state

	def cancel_current(self) -> None:
		"""Ask the running job, if any, to stop."""
		state = self.current()
		if state is not None:
			self.cancel(state.id)

	def wait(self, timeout_seconds: float) -> None:
		"""Block until the current job's thread ends (used at shutdown and by tests)."""
		thread = self._thread
		if thread is not None:
			thread.join(timeout_seconds)

	def _run(self, job_id: int, context: JobContext, work: JobWork) -> None:
		try:
			result = work(context)
		except SourceError as error:
			self._finish(job_id, "failed", None, JobError(error.code, error.message))
		except Exception:
			logger.exception("My Games job %s failed", job_id)
			self._finish(
				job_id, "failed", None, JobError("internal_error", "The job failed unexpectedly.")
			)
		else:
			status: JobStatus = "cancelled" if context.cancelled() else "done"
			self._finish(job_id, status, result, None)

	def _finish(
		self,
		job_id: int,
		status: JobStatus,
		result: JobResult | None,
		error: JobError | None,
	) -> None:
		message = {"done": "Finished", "cancelled": "Stopped", "failed": "Failed"}[status]
		self._update(
			job_id,
			status=status,
			result=result,
			error=error,
			message=message,
			finished_at=self._clock(),
		)

	def _update(self, job_id: int, **changes: object) -> None:
		with self._lock:
			if self._state is not None and self._state.id == job_id:
				self._state = replace(self._state, **changes)  # type: ignore[arg-type]
