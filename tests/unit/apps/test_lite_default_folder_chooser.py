"""Preferences > Default document folder: where its Choose button opens.

A blank box means the Windows Documents folder. ``Path("")`` is the current
directory, which is a directory, so a blank box used to open the chooser in
whatever folder QUILL Lite was started from (#4714 row 10).
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.apps import lite_preferences_save_folder as module  # noqa: E402
from quill.apps.lite_preferences_save_folder import (  # noqa: E402
    DocumentFolderPrefs,
    chooser_start_folder,
)


def test_a_blank_box_starts_in_documents(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    assert chooser_start_folder("", "C:\Docs") == "C:\Docs"
    assert chooser_start_folder("   ", "C:\Docs") == "C:\Docs"


def test_a_real_folder_in_the_box_is_where_it_starts(tmp_path) -> None:
    assert chooser_start_folder(f"  {tmp_path}  ", "C:\Docs") == str(tmp_path)


def test_a_missing_or_relative_folder_falls_back_to_documents(tmp_path, monkeypatch) -> None:
    (tmp_path / "here").mkdir()
    monkeypatch.chdir(tmp_path)
    assert chooser_start_folder(str(tmp_path / "gone"), "C:\Docs") == "C:\Docs"
    # Relative to wherever the app was started is not a place anybody chose.
    assert chooser_start_folder("here", "C:\Docs") == "C:\Docs"


def test_the_choose_button_opens_the_picker_in_documents_when_blank(
    wx_session_app, tmp_path, monkeypatch
) -> None:
    opened: list[str] = []

    class _Picker:
        def __init__(self, _parent, _message, *, defaultPath, style):  # noqa: N803
            opened.append(defaultPath)

        def __enter__(self):
            return self

        def __exit__(self, *_exc):
            return False

        def GetPath(self):  # noqa: N802
            return str(tmp_path)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(module.wx, "DirDialog", _Picker)
    monkeypatch.setattr(module, "show_modal_dialog", lambda *_a, **_k: wx.ID_CANCEL)
    documents = wx.StandardPaths.Get().GetDocumentsDir()
    dialog = wx.Dialog(None, title="Preferences")
    try:
        prefs = DocumentFolderPrefs(
            dialog, wx.BoxSizer(wx.VERTICAL), SimpleNamespace(startup_folder="")
        )
        prefs._choose(None)
        assert opened == [documents]
        assert prefs.folder.GetValue() == ""  # Cancel changes nothing
    finally:
        dialog.Destroy()
