"""The editor's Rich Edit moved onto a class name JAWS does not special-case.

Every check here runs on the real msftedit control, because the whole point of the swap is
that wx keeps working on a window it did not create. Windows only.
"""

from __future__ import annotations

import ctypes
import sys

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="a Windows window class")

_WM_KEYDOWN = 0x0100
_WM_CHAR = 0x0102
_WM_KEYUP = 0x0101
_EM_GETEDITSTYLE = 0x0400 + 205
_SES_EMULATESYSEDIT = 0x1


def _pump(times: int = 20) -> None:
    for _ in range(times):
        wx.YieldIfNeeded()


def _send(hwnd: int, msg: int, wparam: int = 0, lparam: int = 0) -> int:
    user32 = ctypes.WinDLL("user32")
    user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.SendMessageW.argtypes = [
        ctypes.c_void_p,
        ctypes.c_uint,
        ctypes.c_size_t,
        ctypes.c_ssize_t,
    ]
    return int(user32.SendMessageW(ctypes.c_void_p(hwnd), msg, wparam, lparam))


@pytest.fixture
def frame(wx_session_app):
    window = wx.Frame(None, size=(600, 400))
    window.Show()
    _pump()
    yield window
    window.Destroy()
    _pump()


def _rich(frame, *, rehost: bool = True):
    from quill.ui import richedit_neutral_class as neutral

    control = wx.TextCtrl(
        frame, style=wx.TE_MULTILINE | wx.TE_RICH2 | wx.TE_NOHIDESEL | wx.BORDER_NONE
    )
    sizer = wx.BoxSizer(wx.VERTICAL)
    sizer.Add(control, 1, wx.EXPAND)
    frame.SetSizer(sizer)
    frame.Layout()
    moved = neutral.rehost(control) if rehost else False
    _pump()
    return control, moved


def test_the_control_moves_to_the_new_class(frame) -> None:
    from quill.ui import richedit_neutral_class as neutral

    control, moved = _rich(frame)

    assert moved
    assert neutral.class_name(int(control.GetHandle())) == neutral.CLASS_NAME
    assert not neutral.CLASS_NAME.lower().startswith("richedit"), (
        "JAWS matches any class starting with RichEdit; the new name must not"
    )


def test_wx_still_reads_writes_and_raises_text_events(frame) -> None:
    control, _ = _rich(frame)
    seen: list[str] = []
    control.Bind(wx.EVT_TEXT, lambda event: (seen.append(control.GetValue()), event.Skip()))

    control.SetValue("alpha\nbeta")
    control.SetInsertionPointEnd()
    control.WriteText("\ngamma")
    _pump()

    assert control.GetValue() == "alpha\nbeta\ngamma"
    assert seen, "EVT_TEXT must still reach wx: QUILL's modified flag and status bar hang on it"
    assert control.GetNumberOfLines() == 3


def test_selection_and_caret_line_are_the_controls(frame) -> None:
    control, _ = _rich(frame)
    control.SetValue("alpha\nbeta\ngamma")
    control.SetSelection(6, 10)
    _pump()

    assert control.GetSelection() == (6, 10)
    assert control.GetStringSelection() == "beta"
    ok, column, row = control.PositionToXY(8)
    assert (ok, column, row) == (True, 2, 1)


def test_formatting_still_applies(frame) -> None:
    control, _ = _rich(frame)
    control.SetValue("plain bold")
    bold = wx.TextAttr()
    bold.SetFontWeight(wx.FONTWEIGHT_BOLD)

    assert control.SetStyle(6, 10, bold)
    style = wx.TextAttr()
    control.GetStyle(8, style)
    assert style.GetFontWeight() == wx.FONTWEIGHT_BOLD


def test_quills_text_object_model_wrapper_works_on_it(frame) -> None:
    """RTF, headings and Describe Formatting all go through the TOM, by EM_GETOLEINTERFACE."""
    from quill.ui.richedit_editing import RICH, RichEditDocument

    control, _ = _rich(frame)
    wrapper = RichEditDocument(control, RICH)
    wrapper.set_text_mode(RICH)
    control.SetValue("Title\nBody")
    control.SetInsertionPoint(0)
    _pump()

    from quill.ui.richedit_rtf_surface import _get_text_document

    document = _get_text_document(int(control.GetHandle()))
    assert document.Range(0, 5).Text == "Title"


def test_the_braille_fix_can_still_be_applied(frame) -> None:
    from quill.ui.richedit_editing import RichEditDocument

    control, _ = _rich(frame)
    RichEditDocument(control).set_emulate_system_edit(True)

    assert _send(int(control.GetHandle()), _EM_GETEDITSTYLE) & _SES_EMULATESYSEDIT


def test_keys_reach_wx_and_the_control(frame) -> None:
    """A key arrives through wx's own subclass of the new window, as typing does."""
    control, _ = _rich(frame)
    keys: list[int] = []
    control.Bind(wx.EVT_CHAR, lambda event: (keys.append(event.GetKeyCode()), event.Skip()))
    hwnd = int(control.GetHandle())

    for ch in "ok":
        code = ord(ch.upper())
        _send(hwnd, _WM_KEYDOWN, code, 1)
        _send(hwnd, _WM_CHAR, ord(ch), 1)
        _send(hwnd, _WM_KEYUP, code, 0xC0000001)
    _pump()

    assert keys == [ord("o"), ord("k")]
    assert control.GetValue() == "ok"


def test_the_switch_is_off_unless_set_to_one(monkeypatch) -> None:
    from quill.ui import richedit_neutral_class as neutral

    monkeypatch.delenv(neutral.ENV, raising=False)
    assert not neutral.wanted()
    monkeypatch.setenv(neutral.ENV, "0")
    assert not neutral.wanted()
    monkeypatch.setenv(neutral.ENV, "1")
    assert neutral.wanted()


@pytest.mark.parametrize("switch", ["1", None])
def test_both_editor_factories_follow_the_switch(frame, monkeypatch, switch) -> None:
    """QUILL's tabs (create_richedit_rtf) and QUILL Lite (create_richedit_document)."""
    from quill.ui import richedit_neutral_class as neutral
    from quill.ui.richedit_editing import create_richedit_document
    from quill.ui.richedit_rtf_surface import create_richedit_rtf

    if switch:
        monkeypatch.setenv(neutral.ENV, switch)
    else:
        monkeypatch.delenv(neutral.ENV, raising=False)
    expected = neutral.CLASS_NAME if switch else "RICHEDIT50W"

    quill_tab = create_richedit_rtf(wx, frame, wx.TE_MULTILINE, emulate_system_edit=True)
    lite = create_richedit_document(wx, frame, wx.TE_MULTILINE | wx.TE_PROCESS_TAB)

    for surface in (quill_tab, lite):
        hwnd = int(surface.GetHandle())
        assert neutral.class_name(hwnd) == expected
        assert surface.quill_richedit.hwnd() == hwnd, "the wrapper must talk to the new window"
    assert _send(int(quill_tab.GetHandle()), _EM_GETEDITSTYLE) & _SES_EMULATESYSEDIT


def test_a_control_that_is_not_rich_edit_is_left_alone(frame) -> None:
    from quill.ui import richedit_neutral_class as neutral

    plain = wx.TextCtrl(frame, style=wx.TE_MULTILINE)
    before = int(plain.GetHandle())

    assert not neutral.rehost(plain)
    assert int(plain.GetHandle()) == before
