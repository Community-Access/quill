"""The Record Keys event->binding conversion, exercised without a real wx app."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.ui.keybinding_parse import KeybindingParseMixin
from quill.ui.keymap_editor import KeymapEditorMixin
from quill.ui.main_frame_quill_key import QuillKeyMixin

_FAKE_WX = SimpleNamespace(
    WXK_RETURN=13,
    WXK_TAB=9,
    WXK_SPACE=32,
    WXK_ESCAPE=27,
    WXK_DELETE=127,
    WXK_BACK=8,
    WXK_HOME=313,
    WXK_END=312,
    WXK_LEFT=314,
    WXK_RIGHT=316,
    WXK_UP=315,
    WXK_DOWN=317,
    WXK_SHIFT=306,
    WXK_ALT=307,
    WXK_CONTROL=308,
    WXK_RAW_CONTROL=309,
    WXK_WINDOWS_LEFT=393,
    WXK_WINDOWS_RIGHT=394,
    **{f"WXK_F{i}": 339 + i for i in range(1, 13)},
)


class _Stub(KeymapEditorMixin, QuillKeyMixin, KeybindingParseMixin):
    # KeybindingParseMixin is where the three pure parsers (_is_bare_modifier_key,
    # _parse_keybinding, _parse_chord_second_key) now live -- shared by MainFrame
    # and the standalone app frames.
    def __init__(self) -> None:
        self._wx = _FAKE_WX


class _Event:
    def __init__(self, code: int, *, ctrl: bool = False, alt: bool = False, shift: bool = False):
        self._code = code
        self._ctrl = ctrl
        self._alt = alt
        self._shift = shift

    def GetKeyCode(self) -> int:
        return self._code

    def ControlDown(self) -> bool:
        return self._ctrl

    def AltDown(self) -> bool:
        return self._alt

    def ShiftDown(self) -> bool:
        return self._shift


def test_letter_with_modifiers() -> None:
    stub = _Stub()
    assert stub._event_to_binding_string(_Event(ord("K"), ctrl=True, shift=True)) == "Ctrl+Shift+K"


def test_modifier_order_is_ctrl_alt_shift() -> None:
    stub = _Stub()
    got = stub._event_to_binding_string(_Event(ord("M"), ctrl=True, alt=True, shift=True))
    assert got == "Ctrl+Alt+Shift+M"


def test_bare_modifier_returns_none() -> None:
    stub = _Stub()
    assert stub._event_to_binding_string(_Event(_FAKE_WX.WXK_CONTROL, ctrl=True)) is None
    assert stub._event_to_binding_string(_Event(_FAKE_WX.WXK_SHIFT, shift=True)) is None


def test_function_and_named_keys() -> None:
    stub = _Stub()
    assert stub._event_to_binding_string(_Event(_FAKE_WX.WXK_F2)) == "F2"
    assert stub._event_to_binding_string(_Event(_FAKE_WX.WXK_UP, ctrl=True)) == "Ctrl+Up"
    assert stub._event_to_binding_string(_Event(_FAKE_WX.WXK_RETURN, alt=True)) == "Alt+Enter"


def test_plain_letter_uppercased() -> None:
    stub = _Stub()
    assert stub._event_to_binding_string(_Event(ord("a"))) == "A"


# -- #4703 row 34: the shared recorder -------------------------------------------- #


class _RawEvent(_Event):
    """A key-down that also knows its virtual-key code and whether it repeats."""

    def __init__(self, code: int, *, vk: int = 0, repeat: bool = False, **mods: bool) -> None:
        super().__init__(code, **mods)
        self._vk = vk
        self._repeat = repeat

    def GetRawKeyCode(self) -> int:
        return self._vk

    def IsAutoRepeat(self) -> bool:
        return self._repeat


@pytest.mark.parametrize(
    ("vk", "char", "spelled"),
    [
        (0xBA, ";", ";"),
        (0xBB, "=", "="),
        (0xBC, ",", ","),
        (0xBD, "-", "-"),
        (0xBE, ".", "."),
        (0xBF, "/", "/"),
        (0xC0, "`", "`"),
        (0xDB, "[", "["),
        (0xDC, "\\", "\\"),
        (0xDD, "]", "]"),
        (0xDE, "'", "'"),
    ],
)
def test_punctuation_chords_are_recorded_and_searchable(vk: int, char: str, spelled: str) -> None:
    from quill.core.keymap_query import parse_binding

    stub = _Stub()
    got = stub._event_to_binding_string(_RawEvent(ord(char), vk=vk, ctrl=True, shift=True))
    assert got == f"Ctrl+Shift+{spelled}"
    assert parse_binding(got, quill_key_prefix="Ctrl+Shift+`") is not None


def test_a_held_key_is_ignored_until_it_is_pressed_again() -> None:
    stub = _Stub()
    assert (
        stub._event_to_binding_string(_RawEvent(ord("K"), vk=0x4B, ctrl=True, repeat=True)) is None
    )
    assert stub._event_to_binding_string(_RawEvent(ord("K"), vk=0x4B, ctrl=True)) == "Ctrl+K"


def test_every_chord_the_old_table_could_record_keeps_its_spelling() -> None:
    """The editor's own key table is gone; what it recorded is spelled as before.

    Record Keys only writes into the Search box -- nothing it produces is saved
    -- so there is no stored chord to migrate; this pins that no key that worked
    changed its name when the shared recorder took over.
    """
    stub = _Stub()
    old = {
        _FAKE_WX.WXK_RETURN: "Enter",
        _FAKE_WX.WXK_TAB: "Tab",
        _FAKE_WX.WXK_SPACE: "Space",
        _FAKE_WX.WXK_DELETE: "Delete",
        _FAKE_WX.WXK_BACK: "Backspace",
        _FAKE_WX.WXK_HOME: "Home",
        _FAKE_WX.WXK_END: "End",
        _FAKE_WX.WXK_LEFT: "Left",
        _FAKE_WX.WXK_RIGHT: "Right",
        _FAKE_WX.WXK_UP: "Up",
        _FAKE_WX.WXK_DOWN: "Down",
        **{339 + i: f"F{i}" for i in range(1, 13)},
        **{ord(c): c for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"},
    }
    for code, name in old.items():
        assert stub._event_to_binding_string(_RawEvent(code, ctrl=True)) == f"Ctrl+{name}", name
    # Lower-case letters arrive upper-cased, as before.
    assert stub._event_to_binding_string(_RawEvent(ord("a"))) == "A"
