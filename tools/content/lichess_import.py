"""Import the CC0 lichess-org/chess-openings TSV files at a pinned commit into content/."""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import yaml

REPOSITORY = "lichess-org/chess-openings"
TSV_FILES = ("a.tsv", "b.tsv", "c.tsv", "d.tsv", "e.tsv")
LICENSE_FILE = "COPYING.txt"
RAW_URL = "https://raw.githubusercontent.com/{repo}/{commit}/{name}"
SOURCE_FILE = "SOURCE.yaml"
EXPECTED_HEADER = "eco\tname\tpgn"

Fetch = Callable[[str], bytes]


class DatasetImportError(Exception):
	"""The downloaded data does not look like the expected dataset."""


def import_opening_names(commit: str, destination: Path, fetch: Fetch) -> list[Path]:
	"""Download every TSV and the licence at `commit`, check them, and record the source."""
	if len(commit) != 40 or not all(c in "0123456789abcdef" for c in commit):
		raise DatasetImportError("commit must be a full 40-character lowercase SHA")
	destination.mkdir(parents=True, exist_ok=True)
	written: list[Path] = []
	for name in (*TSV_FILES, LICENSE_FILE):
		body = fetch(RAW_URL.format(repo=REPOSITORY, commit=commit, name=name)).decode("utf-8")
		if name.endswith(".tsv") and not body.startswith(EXPECTED_HEADER):
			raise DatasetImportError(f"{name} does not start with the header '{EXPECTED_HEADER}'")
		if name == LICENSE_FILE and "CC0 1.0 Universal" not in body:
			raise DatasetImportError(f"{LICENSE_FILE} is not the CC0 1.0 licence; check before use")
		path = destination / name
		path.write_text(body, encoding="utf-8")
		written.append(path)
	record = {
		"repository": f"https://github.com/{REPOSITORY}",
		"commit": commit,
		"files": list(TSV_FILES),
		"license": "CC0-1.0",
		"license_file": LICENSE_FILE,
		"retrieved_at": datetime.now(UTC).date().isoformat(),
	}
	source = destination / SOURCE_FILE
	source.write_text(yaml.safe_dump(record, sort_keys=False), encoding="utf-8")
	written.append(source)
	return written
