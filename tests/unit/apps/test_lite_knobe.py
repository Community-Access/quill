"""QUILL Lite and a ``.knobe.md``: read-only text, the same record, no write-back (#4155)."""

from __future__ import annotations

import shutil
from pathlib import Path

from quill.core.knobe.reader import COPY_OPENED, NOT_A_KNOBE, ORIGINAL_OPENED
from quill.core.lite.commands import COMMANDS
from quill.ui import knobe_provenance

FIXTURES = Path(__file__).parents[1] / "core" / "fixtures" / "knobe"
DEMO = FIXTURES / "knobe-demo.knobe.md"


def _opened(lite_window, tmp_path: Path):
    path = tmp_path / "lesson.knobe.md"
    shutil.copyfile(DEMO, path)
    win = lite_window("", mode="plain")
    assert win.load(path)
    return win, path


def test_the_row_is_on_the_file_menu_with_no_key_as_in_quill():
    rows = [row for row in COMMANDS if row[3] == "cmd_document_provenance"]
    assert rows == [("&File", "Docu&ment Provenance...", "", "cmd_document_provenance", "")]


def test_opening_shows_the_text_guarded_and_says_the_result(lite_window, tmp_path):
    win, path = _opened(lite_window, tmp_path)
    before = path.read_bytes()
    shown = win.control.GetValue()
    assert shown.strip() and "BEGIN KNOBE B64" not in shown
    assert win.read_only_active()
    assert not win.control.IsEditable()
    assert not win.modified
    results = [said for said in win.announcements if "verified" in said]
    assert results == [
        "Metadata and document text verified. The document text is shown, read-only. "
        "Document Provenance has the details."
    ]
    assert path.read_bytes() == before


def test_save_never_writes_over_the_sealed_file(lite_window, lite_dialogs, tmp_path):
    win, path = _opened(lite_window, tmp_path)
    before = path.read_bytes()
    win.cmd_toggle_read_only()  # even with the guard taken off
    win.control.SetValue("changed")
    asked: list[bool] = []
    win.cmd_save_as = lambda: asked.append(True) or False  # the name box, cancelled
    win.cmd_save()
    assert asked == [True]
    assert path.read_bytes() == before
    assert "is a KNOBE file" in lite_dialogs.args_for("show_message_box_pdf")[0]


def test_provenance_opens_the_text_as_an_untitled_copy(lite_window, tmp_path, monkeypatch):
    win, path = _opened(lite_window, tmp_path)
    monkeypatch.setattr(
        knobe_provenance, "choose_provenance_action", lambda *_a, **_k: ("copy", "")
    )
    fresh = lite_window("", mode="plain")
    win.app.new_window = lambda _mode: fresh
    win.cmd_document_provenance()
    assert fresh.control.GetValue() == win.control.GetValue()
    assert fresh.modified and fresh.path is None
    assert fresh.announcements[-1] == COPY_OPENED
    assert win.read_only_active()  # the KNOBE's own window is untouched


def test_provenance_shows_the_original_file(lite_window, tmp_path, monkeypatch):
    win, path = _opened(lite_window, tmp_path)
    monkeypatch.setattr(
        knobe_provenance, "choose_provenance_action", lambda *_a, **_k: ("original", "")
    )
    fresh = lite_window("", mode="plain")
    win.app.new_window = lambda _mode: fresh
    win.cmd_document_provenance()
    assert "-----BEGIN KNOBE B64-----" in fresh.control.GetValue()
    assert fresh.announcements[-1] == ORIGINAL_OPENED


def test_provenance_on_an_ordinary_document_says_why(lite_window):
    win = lite_window("hello", mode="plain")
    win.announcements.clear()
    win.cmd_document_provenance()
    assert win.announcements == [NOT_A_KNOBE]
