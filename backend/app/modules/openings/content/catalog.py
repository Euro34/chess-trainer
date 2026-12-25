"""Loading all opening content at once: the read-only catalog the API serves from."""

from dataclasses import dataclass
from pathlib import Path

from .issues import ContentIssue, IssueList
from .loader import (
	OPENING_NAMES_DIR,
	OPENINGS_DIR,
	SOURCES_DIR,
	load_course_files,
	load_registry,
	load_trap_files,
	relative,
)
from .opening_names import OpeningNames, load_opening_names
from .schema import SourceEntry
from .traps import TrapBook, TrapValidator
from .validator import Course, CourseValidator


@dataclass(frozen=True)
class Catalog:
	"""Every valid course and trap, the source registry and the opening-name index."""

	courses: dict[str, Course]
	sources: dict[str, SourceEntry]
	opening_names: OpeningNames
	traps: TrapBook

	@property
	def line_count(self) -> int:
		"""Number of lines across all courses."""
		return sum(len(course.lines) for course in self.courses.values())


@dataclass(frozen=True)
class CatalogLoad:
	"""The catalog plus every issue found. Invalid courses are left out of the catalog."""

	catalog: Catalog
	issues: list[ContentIssue]

	@property
	def errors(self) -> list[ContentIssue]:
		"""Issues that make content invalid."""
		return [issue for issue in self.issues if issue.severity == "error"]

	@property
	def warnings(self) -> list[ContentIssue]:
		"""Issues worth reviewing that do not block the content."""
		return [issue for issue in self.issues if issue.severity == "warning"]


def _check_trap_coverage(course: Course, traps: TrapBook, issues: IssueList) -> None:
	"""Every course needs a trap, or says why beginners' games do not offer one."""
	location = f"{OPENINGS_DIR}/{course.file.id}/course.yaml"
	has_trap = bool(traps.through(course))
	if not has_trap and course.file.no_trap_reason is None:
		issues.error(location, "no trap passes through this opening: add one or a no_trap_reason")
	if has_trap and course.file.no_trap_reason is not None:
		issues.error(location, "no_trap_reason is out of date: a trap passes through this opening")


def load_catalog(content_dir: Path) -> CatalogLoad:
	"""Read, validate and index all content under `content_dir`."""
	issues = IssueList()
	registry_file = load_registry(content_dir, issues)
	registry = {source.id: source for source in registry_file.sources} if registry_file else {}
	if registry_file is not None and len(registry) != len(registry_file.sources):
		issues.error(f"{SOURCES_DIR}/sources.yaml", "duplicate source ids")

	names_dir = content_dir / SOURCES_DIR / OPENING_NAMES_DIR
	names, name_issues = load_opening_names(names_dir)
	issues.extend(
		[
			ContentIssue(issue.severity, relative(Path(issue.location), content_dir), issue.message)
			for issue in name_issues
		]
	)

	courses: dict[str, Course] = {}
	for files in load_course_files(content_dir, issues):
		validator = CourseValidator(files, content_dir, registry, names)
		course = validator.validate()
		issues.extend(validator.issues.items)
		if course is None:
			continue
		if course.file.id in courses:
			issues.error(
				relative(files.directory, content_dir), f"duplicate course id '{course.file.id}'"
			)
			continue
		courses[course.file.id] = course

	trap_validator = TrapValidator(content_dir, registry, names, courses)
	traps = TrapBook(trap_validator.validate(load_trap_files(content_dir, issues)))
	issues.extend(trap_validator.issues.items)
	for course in courses.values():
		_check_trap_coverage(course, traps, issues)

	return CatalogLoad(Catalog(courses, registry, names, traps), issues.items)
