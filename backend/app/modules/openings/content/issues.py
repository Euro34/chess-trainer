"""Problems found while loading or validating content."""

from dataclasses import dataclass
from typing import Literal

Severity = Literal["error", "warning"]


@dataclass(frozen=True)
class ContentIssue:
	"""One problem. Errors make the content invalid; warnings are shown but allowed."""

	severity: Severity
	location: str
	message: str

	def __str__(self) -> str:
		return f"{self.severity.upper()} {self.location}: {self.message}"


class IssueList:
	"""Collects issues for one location prefix, e.g. a file path."""

	def __init__(self) -> None:
		self.items: list[ContentIssue] = []

	def error(self, location: str, message: str) -> None:
		"""Record a problem that makes the content invalid."""
		self.items.append(ContentIssue("error", location, message))

	def warning(self, location: str, message: str) -> None:
		"""Record a problem worth reviewing that does not block the content."""
		self.items.append(ContentIssue("warning", location, message))

	def extend(self, issues: list[ContentIssue]) -> None:
		"""Add issues found elsewhere."""
		self.items.extend(issues)

	@property
	def has_errors(self) -> bool:
		"""True if any issue is an error."""
		return any(issue.severity == "error" for issue in self.items)
