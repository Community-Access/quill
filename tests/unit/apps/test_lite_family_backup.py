"""File > Back Up / Restore Family Settings in QUILL Lite: the family's file, not the .qsf.

The same two keyless commands as QUILL's File menu (rule 2), so QUILL
Lite is never ahead of QUILL (rule 10); the shared work is tested in
``tests/unit/ui/test_family_backup_commands.py``.
"""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("wx")

from quill.ui import family_backup_commands as fbc  # noqa: E402


def test_backup_writes_the_family_zip_and_returns_focus(
    wx_session_app, lite_window, tmp_path, monkeypatch
):
    win = lite_window("hello", cursor=0)
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: tmp_path / "family.zip")
    # Radio's default recordings folder is in this computer's Music folder,
    # outside the test's data folder: nothing large to name, so it is spoken.
    from quill.core.quillville import backup_extras

    monkeypatch.setattr(backup_extras, "_extra_folders", lambda _shared: [])
    said: list[str] = []
    monkeypatch.setattr(win, "_announce", lambda message, **_kw: said.append(message))
    result = win.cmd_backup_family_settings()
    assert result is not None and result.ok
    assert (tmp_path / "family.zip").is_file()
    assert said == [result.message]


def test_backup_cancelled_writes_nothing(lite_window, tmp_path, monkeypatch):
    win = lite_window("hello", cursor=0)
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: None)
    assert win.cmd_backup_family_settings() is None
    assert not list(tmp_path.glob("*.zip"))


def test_restore_cancelled_at_the_file_chooser_changes_nothing(lite_window, monkeypatch):
    win = lite_window("hello", cursor=0)
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: None)
    assert win.cmd_restore_family_settings() is None


def test_restore_of_a_wrong_file_says_so(lite_window, tmp_path: Path, monkeypatch):
    win = lite_window("hello", cursor=0)
    bogus = tmp_path / "x.zip"
    bogus.write_bytes(b"PK")
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: bogus)
    said: list[str] = []
    monkeypatch.setattr(fbc, "_message", lambda _p, text, *_a, **_k: said.append(text) or 5100)
    assert win.cmd_restore_family_settings() is None
    assert said and "is not a QUILL family settings backup" in said[0]


def test_the_rows_are_in_file_without_unsafe_default_chords(wx_session_app) -> None:
    from quill.core.keymap import DEFAULT_KEYMAP
    from quill.core.lite.commands import COMMANDS

    rows = {row[3]: row for row in COMMANDS if row[3]}
    assert rows["cmd_backup_family_settings"][0] == "&File"
    assert (
        rows["cmd_backup_family_settings"][2] == DEFAULT_KEYMAP["file.backup_family_settings"] == ""
    )
    assert rows["cmd_restore_family_settings"][0] == "&File"
    assert (
        rows["cmd_restore_family_settings"][2]
        == DEFAULT_KEYMAP["file.restore_family_settings"]
        == ""
    )
