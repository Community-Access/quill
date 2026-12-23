"""``set_spoken_name`` reaches the name a Windows screen reader speaks (#1693).

``SetName`` is inert on wxMSW, so the only proof that matters is the MSAA
``accName`` of the control's own window. The probe below asks for it the way
NVDA and JAWS do (``AccessibleObjectFromWindow`` with ``OBJID_CLIENT``), in
process, on a frame that is never shown.
"""

from __future__ import annotations

import ctypes
import gc
import sys
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.ui.spoken_name import set_spoken_name, spoken_name  # noqa: E402

_OBJID_CLIENT = -4


@pytest.fixture()
def panel(wx_session_app: Any) -> Any:
    frame = wx.Frame(None)
    yield wx.Panel(frame)
    frame.Destroy()
    wx_session_app.Yield()


def _acc_name(window: Any, child: int = 0) -> str | None:
    """The MSAA ``accName`` a screen reader reads for *window*."""
    comtypes_client = pytest.importorskip("comtypes.client")
    comtypes_client.GetModule("oleacc.dll")
    from comtypes.gen.Accessibility import IAccessible

    ptr = ctypes.POINTER(IAccessible)()
    ctypes.oledll.oleacc.AccessibleObjectFromWindow(
        window.GetHandle(),
        ctypes.c_long(_OBJID_CLIENT),
        ctypes.byref(IAccessible._iid_),
        ctypes.byref(ptr),
    )
    return ptr.accName(child)


def test_the_name_is_cleaned_like_a_label_and_the_window_name_is_kept(panel: Any) -> None:
    """Window names double as F1 topic keys, so the helper must not touch them."""
    field = wx.TextCtrl(panel, name="search.query")
    assert set_spoken_name(field, "&Search:") is True
    assert spoken_name(field) == "Search"
    assert field.GetName() == "search.query"


def test_an_empty_name_is_refused(panel: Any) -> None:
    field = wx.TextCtrl(panel)
    assert set_spoken_name(field, "") is False
    assert set_spoken_name(None, "Name") is False
    assert spoken_name(field) == ""


def test_renaming_updates_the_live_helper(panel: Any) -> None:
    field = wx.TextCtrl(panel)
    set_spoken_name(field, "First")
    set_spoken_name(field, "Second")
    assert spoken_name(field) == "Second"


@pytest.mark.skipif(sys.platform != "win32", reason="MSAA is Windows-only")
def test_msaa_reads_the_name_and_it_survives_garbage_collection(panel: Any) -> None:
    """The helper must outlive the call: an unreferenced one speaks as absent."""
    field = wx.TextCtrl(panel)
    button = wx.Button(panel, label="")  # the picture-only shape from the issue
    set_spoken_name(field, "Station search")
    set_spoken_name(button, "Play")
    gc.collect()
    assert _acc_name(field) == "Station search"
    assert _acc_name(button) == "Play"


@pytest.mark.skipif(sys.platform != "win32", reason="MSAA is Windows-only")
def test_list_rows_keep_their_own_names(panel: Any) -> None:
    """Child id 0 is the list; its rows must not all speak as the list."""
    rows = wx.ListBox(panel, choices=["Alpha", "Beta"])
    set_spoken_name(rows, "Results")
    assert _acc_name(rows) == "Results"
    assert _acc_name(rows, 1) == "Alpha"
    assert _acc_name(rows, 2) == "Beta"


@pytest.mark.skipif(sys.platform != "win32", reason="MSAA is Windows-only")
def test_a_spin_double_names_its_inner_edit(panel: Any) -> None:
    spin = wx.SpinCtrlDouble(panel)
    set_spoken_name(spin, "Speed")
    assert _acc_name(spin) == "Speed"
    inner = [child for child in spin.GetChildren() if isinstance(child, wx.TextCtrl)]
    for child in inner:
        assert _acc_name(child) == "Speed"


@pytest.mark.skipif(sys.platform != "win32", reason="MSAA is Windows-only")
def test_shared_show_notes_link_count_tracks_the_current_episode(panel: Any) -> None:
    from quill.ui.notes_reader import NotesReader

    reader = NotesReader(panel, wx.BoxSizer(wx.VERTICAL), announce=lambda _: None)
    reader.set_notes('<a href="https://example.org">Episode</a>', title="One")
    assert _acc_name(reader.links_btn) == "Links, 1 in these notes"
    reader.set_notes("Plain notes", title="Two")
    assert _acc_name(reader.links_btn) == "Links, none in these notes"
    assert not reader.links_btn.IsEnabled()


@pytest.mark.skipif(sys.platform != "win32", reason="MSAA is Windows-only")
def test_recording_interval_has_a_spoken_name_before_and_after_enabling(panel: Any) -> None:
    from quill.core.transcription.options import TIMESTAMP_CHOICES
    from quill.core.transcription.recording_output import RecordingOutput
    from quill.ui.transcribe_options import OutputChoice, OutputDialog

    dialog = OutputDialog(panel, OutputChoice("new", RecordingOutput()))
    try:
        assert not dialog.minutes.IsEnabled()
        assert _acc_name(dialog.minutes) == "Every how many minutes"
        dialog.times.SetSelection(TIMESTAMP_CHOICES.index("interval"))
        dialog._interval()
        assert dialog.minutes.IsEnabled()
        assert _acc_name(dialog.minutes) == "Every how many minutes"
    finally:
        dialog.Destroy()


def test_a_rich_edit_also_carries_its_name_to_ui_automation(panel: Any, monkeypatch) -> None:
    """RichEdit answers UIA itself and ignores accName (it read "RichEdit
    Control" to Narrator as the F1 help body), so its HWND is annotated too;
    a plain edit already reaches UIA through accName and is left alone."""
    from quill.platform.windows import uia_name

    annotated: list[tuple[int, str]] = []
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(
        uia_name, "set_uia_name", lambda hwnd, name: annotated.append((hwnd, name)) or True
    )
    rich = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_RICH2 | wx.TE_READONLY)
    plain = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
    set_spoken_name(rich, "&Help text:")
    set_spoken_name(plain, "Plain text")
    assert annotated == [(int(rich.GetHandle()), "Help text")]
