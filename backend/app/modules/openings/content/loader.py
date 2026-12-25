"""Reading content files from disk into schema models. No chess rules are checked here."""

from dataclasses import dataclass, field
from pathlib import Path

import yaml
from pydantic import BaseModel, ValidationError

from .issues import IssueList
from .schema import CourseFile, LineFile, SourceRegistryFile, TrapFile

OPENINGS_DIR = "openings"
COURSE_FILE = "course.yaml"
LINES_DIR = "lines"
TRAPS_DIR = "traps"
SOURCES_DIR = "sources"
REGISTRY_FILE = "sources.yaml"
OPENING_NAMES_DIR = "lichess-chess-openings"


@dataclass
class CourseFiles:
	"""The parsed files of one course folder. `course` is None if course.yaml is invalid."""

	directory: Path
	course: CourseFile | None
	lines: list[tuple[Path, LineFile]] = field(default_factory=list)


def relative(path: Path, content_dir: Path) -> str:
	"""A path for messages, relative to the content folder when possible."""
	try:
		return str(path.relative_to(content_dir))
	except ValueError:
		return str(path)


def _format_validation_error(error: ValidationError) -> list[str]:
	messages = []
	for detail in error.errors():
		location = ".".join(str(part) for part in detail["loc"]) or "(file)"
		messages.append(f"{location}: {detail['msg']}")
	return messages


def parse_file[ModelT: BaseModel](
	path: Path, model: type[ModelT], content_dir: Path, issues: IssueList
) -> ModelT | None:
	"""Read YAML and validate it against `model`, recording every problem found."""
	location = relative(path, content_dir)
	try:
		data = yaml.safe_load(path.read_text(encoding="utf-8"))
	except (OSError, UnicodeDecodeError) as error:
		issues.error(location, f"cannot read file: {error}")
		return None
	except yaml.YAMLError as error:
		issues.error(location, f"invalid YAML: {error}")
		return None
	try:
		return model.model_validate(data)
	except ValidationError as error:
		for message in _format_validation_error(error):
			issues.error(location, message)
		return None


def load_registry(content_dir: Path, issues: IssueList) -> SourceRegistryFile | None:
	"""Read the source registry."""
	path = content_dir / SOURCES_DIR / REGISTRY_FILE
	if not path.is_file():
		issues.error(relative(path, content_dir), "source registry not found")
		return None
	return parse_file(path, SourceRegistryFile, content_dir, issues)


def load_course_files(content_dir: Path, issues: IssueList) -> list[CourseFiles]:
	"""Read every course folder under openings/."""
	openings = content_dir / OPENINGS_DIR
	courses: list[CourseFiles] = []
	if not openings.is_dir():
		issues.error(relative(openings, content_dir), "openings folder not found")
		return courses
	for directory in sorted(path for path in openings.iterdir() if path.is_dir()):
		course_path = directory / COURSE_FILE
		if not course_path.is_file():
			issues.error(relative(directory, content_dir), f"missing {COURSE_FILE}")
			continue
		files = CourseFiles(directory, parse_file(course_path, CourseFile, content_dir, issues))
		for line_path in sorted((directory / LINES_DIR).glob("*.yaml")):
			line = parse_file(line_path, LineFile, content_dir, issues)
			if line is not None:
				files.lines.append((line_path, line))
		courses.append(files)
	return courses


def load_trap_files(content_dir: Path, issues: IssueList) -> list[tuple[Path, TrapFile]]:
	"""Read every file under traps/. The folder is optional."""
	traps = []
	for path in sorted((content_dir / TRAPS_DIR).glob("*.yaml")):
		trap = parse_file(path, TrapFile, content_dir, issues)
		if trap is not None:
			traps.append((path, trap))
	return traps
