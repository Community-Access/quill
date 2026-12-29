"""Quick Insert's Hear and View, the viewer that stays open, and Statistics
(IW-SR-4, IW-TXT-2, IW-SR-8). Real windows, never shown modally."""

from __future__ import annotations

from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary  # noqa: E402


def _library(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _entry(trigger: str, text: str) -> Abbreviation:
    return Abbreviation(id=trigger, abbreviation=trigger, expansion=text)


@pytest.fixture
def frame(wx_session_app: Any) -> Any:
    window = wx.Frame(None)
    yield window
    for child in list(window.GetChildren()):
        if isinstance(child, wx.Frame):
            child.Destroy()
    window.Destroy()


def test_hear_reads_the_whole_text_with_variables_in_words(frame: Any) -> None:
    from quill.ui.quick_insert_dialog import QuickInsertDialog

    said: list[str] = []
    library = _library(_entry("letter", "Dear ${field:Name},\n${date}\n${cursor}Thanks"))
    dlg = QuickInsertDialog(frame, library, said.append)
    try:
        dlg.hear_selected()
        assert said[-1].startswith("letter: Dear (")
        assert "(today's date)" in said[-1] and "(cursor goes here)" in said[-1]
        assert "${" not in said[-1]
        assert dlg.chosen is None  # hearing chooses nothing and types nothing
    finally:
        dlg.close()


def test_view_closes_the_picker_with_the_entry_chosen_to_view(frame: Any, monkeypatch) -> None:
    from quill.ui.quick_insert_dialog import QuickInsertDialog

    library = _library(_entry("sig", "Jeff\nCommunity Access"))
    dlg = QuickInsertDialog(frame, library, lambda _m: None)
    ended: list[int] = []
    monkeypatch.setattr(dlg.dialog, "EndModal", ended.append)
    try:
        dlg.view_selected()
        assert ended == [wx.ID_OK]
        assert dlg.action == "view" and dlg.chosen is library.abbreviations[0]
    finally:
        dlg.close()


def test_the_viewer_stays_open_and_reopens_at_the_line_you_left(frame: Any) -> None:
    from quill.ui.inkwell_text_viewer import ViewerPlaces, show_text

    places = ViewerPlaces()
    text = "one\ntwo\nthree\nfour"
    viewer = show_text(frame, places, "entry:sig", "Viewing sig", text)
    try:
        assert isinstance(viewer.frame, wx.Frame)  # modeless: not a dialog
        assert viewer.frame.IsShown()
        assert show_text(frame, places, "entry:sig", "Viewing sig", text) is viewer
        viewer.go_to_line(2)
        viewer.frame.Close()  # closing remembers the line
        assert places.lines["entry:sig"] == 2 and "entry:sig" not in places.open
        again = show_text(frame, places, "entry:sig", "Viewing sig", text)
        assert again is not viewer
        assert again.current_line() == 2
        again.frame.Destroy()
    finally:
        if viewer.frame:
            viewer.frame.Destroy()


def test_the_viewers_close_button_closes_it(frame: Any) -> None:
    from quill.ui.inkwell_text_viewer import TextViewer

    viewer = TextViewer(frame, "Viewing sig", "text")
    closed: list[int] = []
    viewer._on_closed = closed.append
    button = viewer.frame.FindWindowById(wx.ID_CLOSE)
    button.ProcessEvent(wx.CommandEvent(wx.wxEVT_BUTTON, wx.ID_CLOSE))
    assert closed == [0]


def test_statistics_open_in_a_viewer_from_the_library(frame: Any, tmp_path) -> None:
    from types import SimpleNamespace

    from quill.ui.inkwell_destination import STATISTICS_TITLE, InkwellDestinationMixin

    class Host(InkwellDestinationMixin):
        pass

    host = Host()
    host.frame = frame
    host._data_dir = tmp_path
    host._library = SimpleNamespace(abbreviations=[])
    host._count_expansion("btw", "by the way")
    viewer = host.open_statistics()
    try:
        assert viewer.frame.GetTitle() == STATISTICS_TITLE
        assert viewer.text.GetValue().startswith("This week you expanded once")
    finally:
        viewer.frame.Destroy()
