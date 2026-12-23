"""Import of the opening-name dataset, with a fake download function."""

from pathlib import Path

import pytest
import yaml

from tools.content.lichess_import import (
	LICENSE_FILE,
	SOURCE_FILE,
	TSV_FILES,
	DatasetImportError,
	Fetch,
	import_opening_names,
)

COMMIT = "0123456789abcdef0123456789abcdef01234567"
TSV = "eco\tname\tpgn\nC50\tItalian Game\t1. e4 e5 2. Nf3 Nc6 3. Bc4\n"
LICENSE = "Creative Commons Legal Code\n\nCC0 1.0 Universal\n"


def fake_fetch(tsv: str = TSV, license_text: str = LICENSE) -> tuple[list[str], Fetch]:
	urls: list[str] = []

	def fetch(url: str) -> bytes:
		urls.append(url)
		return (license_text if url.endswith(LICENSE_FILE) else tsv).encode()

	return urls, fetch


def test_writes_files_and_source_record(tmp_path: Path) -> None:
	urls, fetch = fake_fetch()
	written = import_opening_names(COMMIT, tmp_path, fetch)

	assert {path.name for path in written} == {*TSV_FILES, LICENSE_FILE, SOURCE_FILE}
	assert all(COMMIT in url for url in urls)
	record = yaml.safe_load((tmp_path / SOURCE_FILE).read_text())
	assert record["commit"] == COMMIT
	assert record["license"] == "CC0-1.0"


def test_rejects_short_commit(tmp_path: Path) -> None:
	_, fetch = fake_fetch()
	with pytest.raises(DatasetImportError, match="40-character"):
		import_opening_names("main", tmp_path, fetch)


def test_rejects_unexpected_header(tmp_path: Path) -> None:
	_, fetch = fake_fetch(tsv="code\tname\n")
	with pytest.raises(DatasetImportError, match="header"):
		import_opening_names(COMMIT, tmp_path, fetch)


def test_rejects_changed_licence(tmp_path: Path) -> None:
	_, fetch = fake_fetch(license_text="All rights reserved")
	with pytest.raises(DatasetImportError, match="CC0"):
		import_opening_names(COMMIT, tmp_path, fetch)
