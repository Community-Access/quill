"""Mixed font sizes and author colours on a real Rich Edit (#4513, #4514).

Native readback through the Text Object Model: what the control actually holds
after Grow Font on a mixed selection, after a theme switch and around a Save.
Windows only; skipped where there is no TOM.
"""

from __future__ import annotations

import sys

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Rich Edit TOM")

_RTF = (
    rb"{\rtf1\ansi{\colortbl;\red200\green0\blue0;}"
    rb"{\fs22 body }{\cf1\fs32 red heading}{\fs22  tail}}"
)
_RED = 200  # COLORREF of (200, 0, 0)
_AUTO = -9999997


@pytest.fixture
def surface(wx_session_app):
    from quill.ui.richedit_document_surface import create_richedit_document
    from quill.ui.richedit_editing import RICH

    frame = wx.Frame(None)
    control = create_richedit_document(wx, frame, wx.TE_MULTILINE, RICH)
    wrapper = control.quill_richedit
    if not wrapper.rtf_available():
        frame.Destroy()
        pytest.skip("no Text Object Model on this machine")
    wrapper.set_rtf(_RTF)
    yield control, wrapper
    frame.Destroy()


def _document(wrapper):
    from quill.ui.richedit_rtf_surface import _get_text_document

    return _get_text_document(wrapper.hwnd())


def _font(wrapper, start: int, end: int):
    return _document(wrapper).Range(start, end).Font


def test_grow_font_on_mixed_sizes_steps_each_run(surface) -> None:
    control, wrapper = surface
    text = control.GetValue()
    assert text == "body red heading tail"
    control.SetSelection(0, len(text))
    before = (_font(wrapper, 0, 4).Size, _font(wrapper, 5, 16).Size)
    assert before == (11.0, 16.0)

    assert wrapper.step_font_size(larger=True) is None  # mixed: no one size to report

    body, heading = _font(wrapper, 0, 4).Size, _font(wrapper, 5, 16).Size
    assert body > 11.0 and heading > 16.0, (body, heading)
    assert heading > body, "the runs keep their difference rather than flattening"
    control.Undo()
    assert (_font(wrapper, 0, 4).Size, _font(wrapper, 5, 16).Size) == before


def test_shrink_font_on_one_size_still_reports_the_size(surface) -> None:
    control, wrapper = surface
    control.SetSelection(5, 16)
    size = wrapper.step_font_size(larger=False)
    assert size is not None and size < 16.0
    assert _font(wrapper, 5, 16).Size == size
    assert _font(wrapper, 0, 4).Size == 11.0, "unselected text untouched"


def test_theme_and_save_strip_keep_author_colours(surface) -> None:
    control, wrapper = surface
    wrapper.set_document_color((230, 230, 230))  # dark theme on
    grey = 230 | (230 << 8) | (230 << 16)
    assert _font(wrapper, 0, 4).ForeColor == grey
    assert _font(wrapper, 5, 16).ForeColor == _RED, "theme left the author's red alone"

    wrapper.set_document_color(None)  # what every Save does first
    assert _font(wrapper, 0, 4).ForeColor == _AUTO, "theme colour is not serialized"
    assert _font(wrapper, 5, 16).ForeColor == _RED, "the author's red is saved"
    assert rb"\red230" not in wrapper.get_rtf()
    assert rb"\red200" in wrapper.get_rtf()


def test_main_frame_theme_switch_keeps_author_colours(surface) -> None:
    """wx's SetForegroundColour is SCF_ALL; the theme path must undo that for author runs."""
    from quill.ui.main_frame_rich_theme import RichThemeMixin

    control, wrapper = surface

    class _Host(RichThemeMixin):
        editor = control

        def _current_editor_mode(self) -> str:
            return "rich"

        def _active_richedit(self):
            return wrapper

    foreground = wx.Colour(230, 230, 230)
    with _Host()._rich_author_colours_kept(foreground):
        control.SetForegroundColour(foreground)
    assert _font(wrapper, 5, 16).ForeColor == _RED
    wrapper.set_document_color(None)
    assert _font(wrapper, 0, 4).ForeColor == _AUTO
    assert _font(wrapper, 5, 16).ForeColor == _RED
