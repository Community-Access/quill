"""Import OPML opens the file picker, not Add Podcast (2026-12-14).

Cast's empty library row "Import Podcasts from OPML..." and Ctrl+Alt+I both
opened the Add Podcast window, one window short of the file the listener
asked for. Now the picker comes first and the bulk-import window follows.
"""

from __future__ import annotations

from pathlib import Path

import wx

import quill.ui.podcasts.opml_import_dialog as opml_import_dialog
from quill.ui.main_frame_podcast_dialogs import PodcastDialogsMixin


class _Picker:
    answer = wx.ID_OK
    made: list[str] = []

    def __init__(self, _parent, title, **_kw):
        _Picker.made.append(title)

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False

    def ShowModal(self):
        return _Picker.answer

    def GetPath(self):
        return r"C:\lists\shows.opml"


class _Host(PodcastDialogsMixin):
    def __init__(self):
        self.frame = None
        self.opened_add = 0

    def _podcast_open_add_dialog(self, land: str = "") -> None:
        self.opened_add += 1


def test_import_opml_opens_the_file_picker_then_the_import_window(monkeypatch) -> None:
    opened: list[object] = []
    monkeypatch.setattr(wx, "FileDialog", _Picker)
    monkeypatch.setattr(opml_import_dialog, "open_import_window", lambda h, p: opened.append(p))
    _Picker.made, _Picker.answer = [], wx.ID_OK
    host = _Host()
    host._podcast_open_import_opml()
    assert _Picker.made == ["Import OPML"]
    assert opened == [Path(r"C:\lists\shows.opml")]
    assert host.opened_add == 0  # never the Add Podcast window


def test_cancelling_the_picker_opens_nothing(monkeypatch) -> None:
    opened: list[object] = []
    monkeypatch.setattr(wx, "FileDialog", _Picker)
    monkeypatch.setattr(opml_import_dialog, "open_import_window", lambda h, p: opened.append(p))
    _Picker.made, _Picker.answer = [], wx.ID_CANCEL
    host = _Host()
    host._podcast_open_import_opml()
    assert opened == [] and host.opened_add == 0
