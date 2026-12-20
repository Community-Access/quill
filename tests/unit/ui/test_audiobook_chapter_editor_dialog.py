"""Tests for the audiobook chapter editor (rename / reorder / merge -> plan)."""

from __future__ import annotations

import pytest  # type: ignore[import-not-found]

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.ui.audiobook_chapter_editor_dialog import ChapterEditorDialog  # noqa: E402


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    app.Destroy()


def _make(wx_app):
    frame = wx.Frame(None)
    rows = [
        ("/audio/01 intro.mp3", "intro"),
        ("/audio/02 body.mp3", "body"),
        ("/audio/03 outro.mp3", "outro"),
    ]
    dlg = ChapterEditorDialog(frame, rows=rows, announce=None)
    return frame, dlg


def test_initial_plan_is_one_chapter_per_file(wx_app):
    frame, dlg = _make(wx_app)
    try:
        dlg._on_ok(_FakeEvt())
        plan = dlg._result
        assert plan == [
            ("intro", ["/audio/01 intro.mp3"]),
            ("body", ["/audio/02 body.mp3"]),
            ("outro", ["/audio/03 outro.mp3"]),
        ]
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()


def test_rename_reorder_merge_then_collect(wx_app):
    frame, dlg = _make(wx_app)
    try:
        # Rename chapter 1.
        dlg._chapter_list.SetSelection(0)
        dlg._on_chapter_selected()
        dlg._title_edit.SetValue("Welcome")
        dlg._on_rename()
        # Move chapter 3 (outro) up to position 2.
        dlg._chapter_list.SetSelection(2)
        dlg._on_move(-1)
        # Now order: Welcome, outro, body. Merge body into outro.
        dlg._chapter_list.SetSelection(2)
        dlg._on_merge_up()
        dlg._on_ok(_FakeEvt())
        plan = dlg._result
        assert plan == [
            ("Welcome", ["/audio/01 intro.mp3"]),
            ("outro", ["/audio/03 outro.mp3", "/audio/02 body.mp3"]),
        ]
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()


def test_empty_title_rename_is_rejected(wx_app, monkeypatch):
    # Suppress the modal error box so the headless test does not block.
    import quill.ui.audiobook_chapter_editor_dialog as mod

    monkeypatch.setattr(mod, "show_message_box", lambda *a, **k: None)
    frame, dlg = _make(wx_app)
    try:
        dlg._chapter_list.SetSelection(1)
        dlg._on_chapter_selected()
        dlg._title_edit.SetValue("   ")
        # _on_rename shows an error and leaves the title unchanged (no crash).
        dlg._on_rename()
        assert dlg._chapters[1].title == "body"
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()


class _FakeEvt:
    def Skip(self) -> None:  # noqa: N802 - wx event API
        pass


def test_remove_and_restore(wx_app):
    frame, dlg = _make(wx_app)
    try:
        dlg._chapter_list.SetSelection(1)
        dlg._on_remove()
        dlg._on_ok(_FakeEvt())
        assert [t for t, _p in dlg._result] == ["intro", "outro"]
        # Restore brings back the original three chapters.
        dlg._on_restore()
        dlg._on_ok(_FakeEvt())
        assert [t for t, _p in dlg._result] == ["intro", "body", "outro"]
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()


def test_remove_last_chapter_is_rejected(wx_app, monkeypatch):
    frame, dlg = _make(wx_app)
    try:
        errors: list[str] = []
        monkeypatch.setattr(dlg, "_error", errors.append)
        dlg._chapter_list.SetSelection(0)
        dlg._on_remove()
        dlg._on_remove()
        assert len(dlg._chapters) == 1
        dlg._on_remove()
        assert len(dlg._chapters) == 1
        assert errors  # the refusal was spoken, not silent
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()


def test_import_titles_applies_in_order(wx_app, tmp_path):
    frame, dlg = _make(wx_app)
    try:
        titles = tmp_path / "titles.txt"
        titles.write_text("One\nTwo\n", encoding="utf-8")
        # Bypass the file picker; drive the same code path it feeds.
        from quill.core.speech.chapter_io import titles_from_text

        for chapter, title in zip(
            dlg._chapters, titles_from_text(titles.read_text(encoding="utf-8")), strict=False
        ):
            chapter.title = title
        dlg._refresh_chapter_list()
        dlg._on_ok(_FakeEvt())
        assert [t for t, _p in dlg._result] == ["One", "Two", "outro"]
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()


class _FakeFileDialog:
    """The native picker, answered without a window: OK with a chosen path."""

    path = ""

    def __init__(self, *_args, **_kwargs) -> None:
        pass

    def __enter__(self):
        return self

    def __exit__(self, *_exc) -> None:
        return None

    def ShowModal(self) -> int:  # noqa: N802 - wx API
        return wx.ID_OK

    def GetPath(self) -> str:  # noqa: N802 - wx API
        return self.path


def _import_through_the_picker(dlg, monkeypatch, path) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    said: list[str] = []
    monkeypatch.setattr(dlg, "_error", errors.append)
    monkeypatch.setattr(dlg, "_announce", said.append)
    _FakeFileDialog.path = str(path)
    monkeypatch.setattr(wx, "FileDialog", _FakeFileDialog)
    dlg._on_import_titles()
    return errors, said


def test_import_reads_a_windows_1252_list_and_says_so(wx_app, tmp_path, monkeypatch):
    """#3599: a list saved by an older editor imports, and the encoding is named."""
    frame, dlg = _make(wx_app)
    try:
        titles = tmp_path / "titles.txt"
        titles.write_bytes("Café – One\nNaïve Two\n".encode("cp1252"))
        errors, said = _import_through_the_picker(dlg, monkeypatch, titles)
        assert errors == []
        assert [c.title for c in dlg._chapters] == ["Café – One", "Naïve Two", "outro"]
        assert said and "read as" in said[0] and "1252" in said[0]
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()


def test_import_of_utf8_and_utf16_lists_is_unchanged(wx_app, tmp_path, monkeypatch):
    frame, dlg = _make(wx_app)
    try:
        utf8 = tmp_path / "utf8.txt"
        utf8.write_text("Été\n", encoding="utf-8-sig")
        errors, said = _import_through_the_picker(dlg, monkeypatch, utf8)
        assert errors == [] and dlg._chapters[0].title == "Été"
        assert said == ["Imported 1 title(s) from utf8.txt"]
        utf16 = tmp_path / "utf16.txt"
        utf16.write_text("Un\nDeux\n", encoding="utf-16")
        errors, said = _import_through_the_picker(dlg, monkeypatch, utf16)
        assert errors == [] and [c.title for c in dlg._chapters][:2] == ["Un", "Deux"]
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()


def test_import_of_a_binary_file_is_refused_and_changes_nothing(wx_app, tmp_path, monkeypatch):
    frame, dlg = _make(wx_app)
    try:
        before = [c.title for c in dlg._chapters]
        blob = tmp_path / "cover.txt"
        blob.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
        errors, said = _import_through_the_picker(dlg, monkeypatch, blob)
        assert [c.title for c in dlg._chapters] == before
        assert said == []
        assert len(errors) == 1
        assert "unchanged" in errors[0] and "UTF-8" in errors[0]
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()
