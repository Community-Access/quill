"""A rich load into QUILL's editor keeps the document (Kelly Ford, 2026-12-07).

The braille system-edit setting leaves RICHEDIT50W in plain-text mode, where an
RTF load reports success and leaves the control empty. On the real control,
because the fault is the control's own behaviour and a stand-in cannot have it.
"""

from __future__ import annotations

import sys
from typing import Any

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="RICHEDIT50W is Windows only")

from quill.io.rtf import markdown_to_rtf  # noqa: E402
from quill.ui import richedit_text_mode  # noqa: E402
from quill.ui.richedit_rtf_surface import (  # noqa: E402
    _EM_GETEDITSTYLE,
    _SES_EMULATESYSEDIT,
    RichEditRtfError,
    create_richedit_rtf,
)

TEXT = "The quick brown fox jumps over the lazy dog.\nSecond line has a bold word in it."


@pytest.fixture
def editor(wx_session_app: Any) -> Any:
    """QUILL's editor as it ships: borderless, with system-edit emulation."""
    frame = wx.Frame(None)
    control = create_richedit_rtf(
        wx, frame, wx.TE_MULTILINE | wx.BORDER_NONE, emulate_system_edit=True
    )
    if not control.quill_richedit.rtf_available():
        frame.Destroy()
        pytest.skip("the Text Object Model is not available here")
    yield control
    frame.Destroy()


def test_the_braille_setting_leaves_the_control_in_plain_text_mode(editor: Any) -> None:
    assert richedit_text_mode.is_plain_text_mode(editor.GetHandle())


def test_convert_to_rich_text_keeps_the_text(editor: Any) -> None:
    editor.SetValue(TEXT)
    wrapper = editor.quill_richedit
    wrapper.set_rtf(markdown_to_rtf(editor.GetValue()).encode("utf-8"))
    assert wrapper.get_plain_text() == TEXT
    assert editor.GetValue() == TEXT


def test_an_rtf_load_into_an_empty_editor_arrives(editor: Any) -> None:
    editor.quill_richedit.set_rtf(markdown_to_rtf("One **bold** word.").encode("utf-8"))
    assert editor.GetValue() == "One bold word."


def test_the_braille_setting_survives_the_switch(editor: Any) -> None:
    import ctypes

    editor.SetValue(TEXT)
    editor.quill_richedit.set_rtf(markdown_to_rtf(TEXT).encode("utf-8"))
    handle = editor.GetHandle()
    assert not richedit_text_mode.is_plain_text_mode(handle)
    style = ctypes.windll.user32.SendMessageW(handle, _EM_GETEDITSTYLE, 0, 0)
    assert style & _SES_EMULATESYSEDIT


def test_a_load_that_fails_puts_the_text_back(editor: Any, tmp_path: Any) -> None:
    editor.SetValue(TEXT)
    with pytest.raises(RichEditRtfError):
        editor.quill_richedit.load_rtf(str(tmp_path / "missing.rtf"))
    assert editor.GetValue() == TEXT


def test_a_control_already_in_rich_text_mode_is_left_alone(wx_session_app: Any) -> None:
    frame = wx.Frame(None)
    try:
        control = create_richedit_rtf(wx, frame, wx.TE_MULTILINE)
        control.SetValue(TEXT)
        assert richedit_text_mode.enter_rich_text_mode(control.GetHandle()) is None
        assert control.GetValue() == TEXT
    finally:
        frame.Destroy()


@pytest.mark.parametrize("mode", ["plain", "rich"])
def test_quill_lites_editor_has_the_braille_setting_and_still_takes_rich_text(
    wx_session_app: Any, mode: str
) -> None:
    """Lite's editor gained the braille setting on 2026-12-07; it must not gain the fault.

    Its factory sets rich text mode straight after the setting, so the control
    is never left in the plain-text mode that discards a rich load.
    """
    import ctypes

    from quill.ui.richedit_document_surface import create_braille_ready_document

    frame = wx.Frame(None)
    try:
        control = create_braille_ready_document(wx, frame, wx.TE_MULTILINE, mode)
        wrapper = control.quill_richedit
        if not wrapper.rtf_available():
            pytest.skip("the Text Object Model is not available here")
        handle = control.GetHandle()
        style = ctypes.windll.user32.SendMessageW(handle, _EM_GETEDITSTYLE, 0, 0)
        assert style & _SES_EMULATESYSEDIT
        assert not richedit_text_mode.is_plain_text_mode(handle)
        control.SetValue(TEXT)
        wrapper.set_rtf(markdown_to_rtf(control.GetValue()).encode("utf-8"))
        assert control.GetValue() == TEXT
    finally:
        frame.Destroy()
