"""The profile picker gives each row its description for the reader (#4705 row 19).

Arrowing through the profiles, the screen reader speaks each row's name itself;
the app announces nothing (GATE-13). The description rides on the row as its
accessible description, so the reader says it in the same breath, once.
"""

from __future__ import annotations

import sys

import pytest

wx = pytest.importorskip("wx")

from quill.ui.profile_picker import ProfilePickerDialog  # noqa: E402

_ENTRIES = [
    ("builtin", "writer", "Writer", "For long-form writing.\nQuiet  and focused."),
    ("builtin", "coder", "Coder", "Code navigation and checks."),
    ("custom", "blank", "Blank", ""),
]


@pytest.fixture
def picker(wx_session_app):
    frame = wx.Frame(None)
    dlg = ProfilePickerDialog(frame, wx, entries=_ENTRIES, active_profile_id="coder")
    yield dlg
    dlg.dialog.Destroy()
    frame.Destroy()


def test_each_row_has_its_description(picker) -> None:
    assert picker.description_for(0) == "For long-form writing. Quiet and focused."
    assert picker.description_for(1) == "Code navigation and checks."
    assert picker.description_for(2) == ""
    assert picker.description_for(3) == ""
    assert picker.description_for(-1) == ""


@pytest.mark.skipif(sys.platform != "win32", reason="MSAA is Windows-only")
def test_rows_answer_acc_description_and_defer_everything_else(picker) -> None:
    accessible = picker.listbox.GetAccessible()
    if accessible is None:
        pytest.skip("wxPython built without accessibility")
    assert accessible is picker._list_accessible
    # MSAA child ids are 1-based.
    assert accessible.GetDescription(1) == (wx.ACC_OK, "For long-form writing. Quiet and focused.")
    assert accessible.GetDescription(2) == (wx.ACC_OK, "Code navigation and checks.")
    # No description: nothing extra is said.
    assert accessible.GetDescription(3)[0] == wx.ACC_NOT_IMPLEMENTED
    # The list itself, and its names, stay the native control's own.
    assert accessible.GetDescription(0)[0] == wx.ACC_NOT_IMPLEMENTED
    assert accessible.GetName(1)[0] == wx.ACC_NOT_IMPLEMENTED


def test_selection_still_fills_the_description_box(picker) -> None:
    assert picker.description.GetValue() == str(_ENTRIES[1][3])
    picker.listbox.SetSelection(0)
    picker._refresh_description()
    assert picker.description.GetValue() == str(_ENTRIES[0][3])
