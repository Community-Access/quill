"""Send editing keys through the Clip Editor's actual character hook and save handler."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.podcasts.clips import Clip
from quill.ui.podcasts.clip_editor_dialog import ClipEditorDialog


def _editor(edge):
    def field(value):
        box = SimpleNamespace(value=value)
        box.GetValue = lambda: box.value
        return box

    editor = SimpleNamespace(
        start_box=field("00:10"),
        end_box=field("03:00"),
        title_box=field("Clip"),
        clip=Clip("id", "show", "episode", "Clip", 10000, 180000),
        _ctx=SimpleNamespace(duration=lambda: 300000),
        _snap=Mock(),
        _say=Mock(),
    )
    box = editor.start_box if edge == "start" else editor.end_box
    editor.FindFocus = lambda: box
    editor._edge = lambda: ClipEditorDialog._edge(editor)
    editor._read = lambda: ClipEditorDialog._read(editor)
    return editor, box


def _type(editor, box, text):
    for char in text:
        event = Mock()
        event.GetKeyCode.return_value = ord(char.upper())
        event.GetUnicodeKey.return_value = ord(char)
        event.ControlDown.return_value = event.AltDown.return_value = False
        event.ShiftDown.return_value = char.isupper()
        ClipEditorDialog._on_key(editor, event)
        if event.Skip.called:
            box.value += char


@pytest.mark.parametrize("edge", ["start", "end"])
@pytest.mark.parametrize(
    "text,amount", [("+45s", 45000), ("+45S", 45000), ("+45 secs", 45000), ("+2 mins", 120000)]
)
def test_relative_time_units_reach_the_focused_field_and_save(edge, text, amount):
    editor, box = _editor(edge)
    box.value = ""
    _type(editor, box, text)
    assert box.value == text
    editor._snap.assert_not_called()
    save = Mock()
    ClipEditorDialog._on_save(editor, save)
    save.Skip.assert_called_once()
    if edge == "start":
        assert editor.clip.start_ms == amount
    else:
        assert editor.clip.end_ms == 10000 + amount


@pytest.mark.parametrize("edge", ["start", "end"])
@pytest.mark.parametrize("letter", ["s", "w"])
def test_clock_times_still_support_snap_shortcuts(edge, letter):
    editor, box = _editor(edge)
    original = box.value
    _type(editor, box, letter)
    editor._snap.assert_called_once_with(edge, word=letter == "w")
    assert box.value == original


@pytest.mark.parametrize("edge", ["start", "end"])
def test_word_shortcut_does_not_move_an_edge_mid_expression(edge):
    editor, box = _editor(edge)
    box.value = " -1"
    _type(editor, box, "w")
    assert box.value == " -1w"
    editor._snap.assert_not_called()
