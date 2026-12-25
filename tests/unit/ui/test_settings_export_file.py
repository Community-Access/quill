"""Export Settings says "exported" only when the file was written (#4691 row 25, file branch)."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from quill.ui.settings_export_file import write_settings_export


def test_a_good_write_reports_nothing_and_replaces_the_file(tmp_path: Path) -> None:
    target = tmp_path / "mine.qsf"
    target.write_text('{"old": true}', encoding="utf-8")
    said: list[str] = []

    assert write_settings_export(target, {"theme": "dark"}, said.append) is True

    assert json.loads(target.read_text(encoding="utf-8")) == {"theme": "dark"}
    assert said == []


def test_a_failed_write_is_reported_and_the_previous_export_survives(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target = tmp_path / "mine.qsf"
    target.write_text('{"old": true}', encoding="utf-8")
    said: list[str] = []

    def refuse(*_a: object, **_k: object) -> None:
        raise PermissionError("the file is locked")

    monkeypatch.setattr(os, "replace", refuse)

    assert write_settings_export(target, {"theme": "dark"}, said.append) is False

    assert target.read_text(encoding="utf-8") == '{"old": true}', "not truncated, not replaced"
    assert len(said) == 1
    assert said[0].startswith("Could not export settings to mine.qsf: the file is locked.")
    assert "was not changed" in said[0]


def test_a_payload_that_is_not_json_is_reported_not_raised(tmp_path: Path) -> None:
    target = tmp_path / "mine.qsf"
    said: list[str] = []

    assert write_settings_export(target, {"bad": object()}, said.append) is False

    assert not target.exists()
    assert said and said[0].startswith("Could not export settings to mine.qsf")
    assert "was not changed" not in said[0], "there was no earlier file to keep"
