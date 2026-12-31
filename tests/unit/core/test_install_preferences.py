"""The family's one install preference: Show Each Installer's Full Setup Window (off by default)."""

from __future__ import annotations

import json
from pathlib import Path

from quill.core import install_preferences as prefs


def test_quiet_is_the_default_and_a_broken_file_is_quiet(tmp_path: Path) -> None:
    path = tmp_path / prefs.FILE_NAME
    assert prefs.show_setup_window(path) is False  # no file
    path.write_text("{not json", encoding="utf-8")
    assert prefs.show_setup_window(path) is False
    path.write_text(json.dumps({"show_setup_window": "yes"}), encoding="utf-8")
    assert prefs.show_setup_window(path) is False  # only a real true counts


def test_turning_it_on_and_off_keeps_anything_else_in_the_file(tmp_path: Path) -> None:
    path = tmp_path / prefs.FILE_NAME
    path.write_text(json.dumps({"something_later": 3}), encoding="utf-8")
    prefs.set_show_setup_window(True, path)
    assert prefs.show_setup_window(path) is True
    prefs.set_show_setup_window(False, path)
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "something_later": 3,
        "show_setup_window": False,
    }
