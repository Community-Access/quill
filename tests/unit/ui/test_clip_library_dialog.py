"""Behavioral tests for ClipLibraryDialog (#895)."""

from __future__ import annotations

from pathlib import Path

import pytest
import wx

from quill.core.clip_library import ClipLibrary
from quill.core.fragment import Fragment, FragmentFormat
from quill.ui.clip_library_dialog import ClipLibraryDialog
from tests.wx_session import shared_wx_app

#: Serialized onto one worker under ``-n --dist loadgroup``: this file uses
#: the real Windows clipboard (wx.TheClipboard.Open/GetData), which the whole
#: desktop shares -- this is the file whose worker died in 2026-08.
#: See ``pytest_collection_modifyitems`` in ``tests/conftest.py``.
pytestmark = pytest.mark.machine_global


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    app.Destroy()


def _dialog(wx_app, tmp_path: Path, *, promote_cb=None):
    library = ClipLibrary(tmp_path)
    library.remember(Fragment(markup="first clip", title="First"))
    library.remember(Fragment(markup="second clip", title="Second"))
    frame = wx.Frame(None)
    dlg = ClipLibraryDialog(frame, library, promote_cb=promote_cb)
    return dlg, frame, library


def test_lists_entries_newest_first(wx_app, tmp_path: Path) -> None:
    dlg, frame, _lib = _dialog(wx_app, tmp_path)
    assert dlg._listbox.GetCount() == 2
    assert "Second" in dlg._listbox.GetString(0)
    dlg.dialog.Destroy()
    frame.Destroy()


def test_search_filters_the_list(wx_app, tmp_path: Path) -> None:
    dlg, frame, _lib = _dialog(wx_app, tmp_path)
    dlg._search.SetValue("first")
    dlg._on_search(None)
    assert dlg._listbox.GetCount() == 1
    assert "First" in dlg._listbox.GetString(0)
    dlg.dialog.Destroy()
    frame.Destroy()


def test_favorite_toggle_updates_label_and_tag(wx_app, tmp_path: Path) -> None:
    dlg, frame, lib = _dialog(wx_app, tmp_path)
    dlg._listbox.SetSelection(0)
    dlg._on_selection_changed(None)
    assert dlg._btn_favorite.GetLabel() == "&Favorite"
    dlg._on_favorite(None)
    assert lib.entry(dlg._indices[0]).favorite is True
    assert "[favorite]" in dlg._listbox.GetString(0)
    dlg.dialog.Destroy()
    frame.Destroy()


def _answer(monkeypatch, result: int) -> list[str]:
    asked: list[str] = []

    def fake(message, caption, style, parent=None, **_k):
        asked.append(message)
        return result

    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", fake)
    return asked


def test_remove_deletes_the_selected_entry(wx_app, tmp_path: Path, monkeypatch) -> None:
    asked = _answer(monkeypatch, wx.YES)
    dlg, frame, lib = _dialog(wx_app, tmp_path)
    dlg._listbox.SetSelection(0)
    dlg._on_selection_changed(None)
    dlg._on_remove(None)
    assert len(lib) == 1 and asked
    dlg.dialog.Destroy()
    frame.Destroy()


def test_remove_asks_first_and_no_keeps_the_clip(wx_app, tmp_path: Path, monkeypatch) -> None:
    _answer(monkeypatch, wx.NO)
    dlg, frame, lib = _dialog(wx_app, tmp_path)
    dlg._listbox.SetSelection(0)
    dlg._on_remove(None)
    assert len(lib) == 2
    dlg.dialog.Destroy()
    frame.Destroy()


def test_favorite_and_remove_keep_the_place_in_the_list(
    wx_app, tmp_path: Path, monkeypatch
) -> None:
    """Every handler rebuilt the list and selected row 1: the next Remove hit the wrong clip."""
    _answer(monkeypatch, wx.YES)
    library = ClipLibrary(tmp_path)
    for n in range(6):
        library.remember(Fragment(markup=f"clip {n}", title=f"Clip {n}"))
    frame = wx.Frame(None)
    dlg = ClipLibraryDialog(frame, library)
    try:
        dlg._listbox.Deselect(0)  # a multi-select list: clear, then choose
        dlg._listbox.SetSelection(3)
        title = dlg._listbox.GetString(3)
        dlg._on_favorite(None)
        # Favorites may sort first, so the clip can move; the cursor goes with it.
        (row,) = dlg._listbox.GetSelections()
        assert title in dlg._listbox.GetString(row)
        dlg._listbox.Deselect(row)
        dlg._listbox.SetSelection(3)
        dlg._on_remove(None)
        assert list(dlg._listbox.GetSelections()) == [3]  # the neighbour that took its place
        assert dlg._listbox.GetCount() == 5
    finally:
        dlg.dialog.Destroy()
        frame.Destroy()


def test_promote_calls_the_supplied_callback_with_the_real_index(wx_app, tmp_path: Path) -> None:
    calls: list[int] = []
    dlg, frame, _lib = _dialog(wx_app, tmp_path, promote_cb=calls.append)
    # The list is multi-select now (several clips can be marked and combined),
    # so moving to another entry means deselecting the one the dialog opened on
    # -- which is exactly what an arrow key does.
    dlg._listbox.Deselect(0)
    dlg._listbox.SetSelection(1)
    dlg._on_selection_changed(None)
    expected_index = dlg._indices[1]
    dlg._on_promote(None)
    assert calls == [expected_index]
    dlg.dialog.Destroy()
    frame.Destroy()


def test_copy_uses_the_configured_content_format(wx_app, tmp_path: Path) -> None:
    library = ClipLibrary(tmp_path)
    library.remember(Fragment(markup="**bold** clip", title="Formatted"))
    frame = wx.Frame(None)
    dlg = ClipLibraryDialog(frame, library, content_format=FragmentFormat.MARKDOWN)
    dlg._listbox.SetSelection(0)
    dlg._on_selection_changed(None)
    dlg._on_copy(None)
    assert wx.TheClipboard.Open()
    data = wx.TextDataObject()
    wx.TheClipboard.GetData(data)
    wx.TheClipboard.Close()
    assert data.GetText() == "**bold** clip"
    dlg.dialog.Destroy()
    frame.Destroy()


def test_copy_defaults_to_plain_text_format(wx_app, tmp_path: Path) -> None:
    library = ClipLibrary(tmp_path)
    library.remember(Fragment(markup="**bold** clip", title="Formatted"))
    frame = wx.Frame(None)
    dlg = ClipLibraryDialog(frame, library)
    dlg._listbox.SetSelection(0)
    dlg._on_selection_changed(None)
    dlg._on_copy(None)
    assert wx.TheClipboard.Open()
    data = wx.TextDataObject()
    wx.TheClipboard.GetData(data)
    wx.TheClipboard.Close()
    assert data.GetText() == "bold clip"
    dlg.dialog.Destroy()
    frame.Destroy()


def test_no_selection_disables_action_buttons(wx_app, tmp_path: Path) -> None:
    library = ClipLibrary(tmp_path)  # empty
    frame = wx.Frame(None)
    dlg = ClipLibraryDialog(frame, library)
    assert not dlg._btn_copy.IsEnabled()
    assert not dlg._btn_favorite.IsEnabled()
    assert not dlg._btn_promote.IsEnabled()
    assert not dlg._btn_remove.IsEnabled()
    dlg.dialog.Destroy()
    frame.Destroy()
