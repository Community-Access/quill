"""Back Up / Restore Family Settings from an app's own first menu.

Restore must say which apps it will change, refuse while another QUILL app is
open, ask Yes or No, and write nothing before Yes -- not even the staged copy.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.quillville.backup import BackupSource, backup_family_settings

wx = pytest.importorskip("wx")

from quill.ui import family_backup_commands as fbc  # noqa: E402


@pytest.fixture
def backup_file(tmp_path: Path) -> Path:
    folder = tmp_path / "old"
    folder.mkdir()
    (folder / "settings.json").write_text('{"font": 21}', encoding="utf-8")
    target = tmp_path / "family.zip"
    sources = [BackupSource("radio", "Quill Radio", folder, ("settings.json",))]
    assert backup_family_settings(target, stamped="2026-12-27", sources=sources).ok
    return target


@pytest.fixture
def boxes(monkeypatch: pytest.MonkeyPatch):
    """Every message box: its text, answered Yes unless the test says otherwise."""
    said: list[tuple[str, bool]] = []
    answer = {"value": wx.ID_YES}

    def fake(_parent, text, _title, *, show_modal, question=False):
        said.append((text, question))
        return answer["value"] if question else wx.ID_OK

    monkeypatch.setattr(fbc, "_message", fake)
    return said, answer


def _choose(monkeypatch: pytest.MonkeyPatch, path: Path | None) -> None:
    monkeypatch.setattr(fbc, "_choose", lambda *_a, **_k: path)


def test_backup_writes_the_family_file_and_announces_it(wx_session_app, tmp_path, monkeypatch):
    target = tmp_path / "out" / "mine"
    _choose(monkeypatch, target)
    folder = tmp_path / "data"
    folder.mkdir()
    (folder / "player_sound.json").write_text("{}", encoding="utf-8")
    said: list[str] = []
    result = fbc.back_up_family_settings(
        None,
        announce=said.append,
        sources=[BackupSource("player", "QUILL Player", folder, ("player_sound.json",))],
    )
    assert result.ok and (tmp_path / "out" / "mine.zip").is_file()
    assert said == [result.message] and "QUILL Player" in said[0]


def test_backup_cancelled_says_and_writes_nothing(wx_session_app, monkeypatch):
    _choose(monkeypatch, None)
    said: list[str] = []
    assert fbc.back_up_family_settings(None, announce=said.append) is None
    assert said == []


def test_restore_names_the_apps_asks_and_stages_only_on_yes(
    wx_session_app, backup_file, tmp_path, monkeypatch, boxes
):
    said, _answer = boxes
    _choose(monkeypatch, backup_file)
    stage = tmp_path / "machine"
    pending = fbc.restore_family_settings(
        None, app_key="cast", app_name="QUILL Cast", open_apps=list, stage_folder=stage
    )
    assert pending is not None and pending.apps == (("radio", "Quill Radio"),)
    question = [text for text, asked in said if asked]
    assert len(question) == 1
    assert "This backup has the settings of Quill Radio." in question[0]
    assert "Nothing is written yet" in question[0] and "close QUILL Cast" in question[0]
    assert said[-1][0].startswith("The restore is ready. Close QUILL Cast now")


def test_restore_answered_no_writes_nothing(
    wx_session_app, backup_file, tmp_path, monkeypatch, boxes
):
    _said, answer = boxes
    answer["value"] = wx.ID_NO
    _choose(monkeypatch, backup_file)
    stage = tmp_path / "machine"
    assert (
        fbc.restore_family_settings(
            None, app_key="cast", app_name="QUILL Cast", open_apps=list, stage_folder=stage
        )
        is None
    )
    assert not stage.exists()


def test_restore_stops_while_another_app_is_open(
    wx_session_app, backup_file, tmp_path, monkeypatch, boxes
):
    said, _answer = boxes
    _choose(monkeypatch, backup_file)
    stage = tmp_path / "machine"
    result = fbc.restore_family_settings(
        None,
        app_key="cast",
        app_name="QUILL Cast",
        open_apps=lambda: ["Quill Radio", "QUILL"],
        stage_folder=stage,
    )
    assert result is None and not stage.exists()
    assert said == [
        (
            "Close Quill Radio and QUILL first, then restore. An app that is open writes "
            "its own settings back when it closes, over the restored ones. Nothing was "
            "changed.",
            False,
        )
    ]


def test_restore_refuses_a_file_that_is_not_a_backup(wx_session_app, tmp_path, monkeypatch, boxes):
    said, _answer = boxes
    bogus = tmp_path / "holiday.zip"
    bogus.write_bytes(b"PK")
    _choose(monkeypatch, bogus)
    assert fbc.restore_family_settings(None, app_key="quill", app_name="QUILL") is None
    assert "is not a QUILL family settings backup" in said[0][0]


def test_restore_refuses_same_app_archive_changed_while_confirming(
    backup_file, tmp_path, monkeypatch
):
    import zipfile

    _choose(monkeypatch, backup_file)
    stage = tmp_path / "machine"
    said = []

    def message(_parent, text, _title, *, show_modal, question=False):
        said.append(text)
        if question:
            with zipfile.ZipFile(backup_file, "a") as archive:
                archive.comment = b"changed during confirmation"
            return wx.ID_YES
        return wx.ID_OK

    monkeypatch.setattr(fbc, "_message", message)
    result = fbc.restore_family_settings(
        None, app_key="cast", app_name="QUILL Cast", open_apps=list, stage_folder=stage
    )
    assert result is None
    assert not (stage / "pending-family-restore.zip").exists()
    assert "could not be made ready" in said[-1]
