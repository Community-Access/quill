"""Clip Library, Describe Character and Browse read the text the caret is on,
not the text an emoji's worth of positions further along (#4525).

A real Rich Edit counts an emoji as two positions; ``GetValue`` as one
character. No clipboard and no saved collection: the library is a stand-in.
"""

from __future__ import annotations

import sys
from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="native Rich Edit positions")

_TEXT = "\U0001f600\U0001f600 first\nsecond line \U0001f44d here"


@pytest.fixture
def editor(wx_session_app):
    frame = wx.Frame(None)
    ctrl = wx.TextCtrl(frame, style=wx.TE_MULTILINE | wx.TE_RICH2)
    ctrl.ChangeValue(_TEXT)
    yield ctrl
    frame.Destroy()


def _native(text: str, index: int) -> int:
    from quill.core.text_units import native_offset

    return native_offset(text, index)


class _Library:
    def __init__(self) -> None:
        self.kept: list[str] = []

    def remember(self, fragment) -> bool:
        self.kept.append(fragment.markup)
        return True


def test_clip_library_keeps_exactly_the_selected_text(editor) -> None:
    from quill.ui.main_frame_clip_library import ClipLibraryMixin

    library = _Library()
    host = SimpleNamespace(editor=editor, _announce=lambda _m: None)
    host._clip_library = lambda: library
    start = _TEXT.index("second")
    editor.SetSelection(_native(_TEXT, start), _native(_TEXT, start + len("second line")))
    ClipLibraryMixin.keep_selection_in_clip_library(host)
    assert library.kept == ["second line"]


def test_clip_library_autocapture_takes_the_selection_across_an_emoji(editor) -> None:
    from quill.ui.main_frame_clip_library import ClipLibraryMixin

    library = _Library()
    host = SimpleNamespace(editor=editor, settings=SimpleNamespace(clip_library_autocapture=True))
    host._clip_library = lambda: library
    start = _TEXT.index("line")
    end = _TEXT.index(" here")
    editor.SetSelection(_native(_TEXT, start), _native(_TEXT, end))
    ClipLibraryMixin._on_editor_text_copy(host, SimpleNamespace(Skip=lambda: None))
    assert library.kept == ["line \U0001f44d"]


def test_describe_character_names_the_character_at_the_caret(editor) -> None:
    from quill.ui.main_frame_classic_editor import ClassicEditorMixin

    said: list[str] = []

    class _Host(ClassicEditorMixin):
        _set_status = staticmethod(said.append)

    host = _Host()
    host.editor = editor
    editor.SetInsertionPoint(_native(_TEXT, _TEXT.index("f")))
    ClassicEditorMixin.describe_character(host)
    assert said[0].startswith("f "), said
    editor.SetInsertionPoint(_native(_TEXT, _TEXT.index("\U0001f44d")))
    ClassicEditorMixin.describe_character(host)
    assert "THUMBS UP" in said[-1], said


def test_browse_moves_to_the_next_and_previous_target_past_emoji(editor) -> None:
    from quill.ui.main_frame_browse import BrowseModeMixin

    second = _TEXT.index("second")
    landed: list[tuple[str, int, int]] = []
    ring: list[int] = []

    class _Host(BrowseModeMixin):
        settings = SimpleNamespace(browse_mode_wrap=False)
        document = SimpleNamespace(path=None)
        _location_ring = SimpleNamespace(record=ring.append)

        def _record_location_before_jump(self) -> None:
            pass

        def _move_point(self, position: int) -> None:
            editor.SetInsertionPoint(position)

        def _browse_landing(self, text, target, noun, positions, heading_level) -> str:
            return text[target : target + 6]

        def _browse_feedback_move(self, prefix: str, line: int, column: int) -> None:
            landed.append((prefix, line, column))

    host = _Host()
    host.editor = editor
    # The caret just after "first": as indices that is before "second", but
    # the raw control position is two further on (the two leading emoji).
    editor.SetInsertionPoint(_native(_TEXT, second - 2))
    host._browse_jump_to_positions([0, second], "paragraph", reverse=False)
    assert landed[-1] == ("second", 2, 1)
    assert editor.GetInsertionPoint() == _native(_TEXT, second)
    assert ring[-1] == _native(_TEXT, second)

    host._browse_jump_to_positions([0, second], "paragraph", reverse=True)
    assert landed[-1][0] == _TEXT[0:6]
    assert editor.GetInsertionPoint() == 0
