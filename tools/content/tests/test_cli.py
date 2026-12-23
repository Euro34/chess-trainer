"""The validate command on a valid and an invalid content folder."""

from pathlib import Path

import pytest
from tests.content_tree import ContentTree

from app.core.config import Settings
from tools.content.__main__ import cmd_validate


def test_valid_content_exits_zero(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
	settings = Settings(content_dir=ContentTree(tmp_path / "content").write())
	assert cmd_validate(settings) == 0
	output = capsys.readouterr().out
	assert "italian-test: 2 lines" in output
	assert "0 errors" in output


def test_invalid_content_exits_one(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
	tree = ContentTree(tmp_path / "content")
	tree.line("two-knights")["moves"][-1] = "Qh8"
	settings = Settings(content_dir=tree.write())
	assert cmd_validate(settings) == 1
	output = capsys.readouterr().out
	assert "illegal move" in output
	assert "0 errors" not in output
