"""What a keystroke means to system-wide expansion: reading keys and reader echoes.

From a JAWS user's key trace in classic Outlook (2026-12): Insert+Up Arrow
("say current line") cancelled the Backspace undo, and JAWS's re-injected copy
of every Backspace was counted as a second one.
"""

from __future__ import annotations

import sys

import pytest

from quill.core.expansion.keystrokes import (
    ECHO_WINDOW_SECONDS,
    READER_KEY_STALE_SECONDS,
    EchoFilter,
    KeyKind,
    ReaderKeyState,
    classify_key,
)
from quill.core.expansion.undo import UndoPlan

_BACK, _TAB, _UP, _HOME, _INSERT, _CAPS, _ESC, _A = 0x08, 0x09, 0x26, 0x24, 0x2D, 0x14, 0x1B, 0x41
#: The extra-info value JAWS stamps on its copies; nothing here depends on it.
_JAWS_EXTRA = 0x45789400


# -- reading keys ----------------------------------------------------------- #


@pytest.mark.parametrize("vk", [_UP, _HOME, 0x22, 0x2E, _ESC, 0x70])
def test_a_navigation_key_is_a_caret_move(vk: int) -> None:
    assert classify_key(vk, reader_key_held=False) is KeyKind.CARET_MOVE


@pytest.mark.parametrize("vk", [_UP, _HOME, _A, _TAB, _BACK])
def test_with_the_reader_key_held_every_key_is_reading(vk: int) -> None:
    # Insert+Up Arrow, Insert+Home, Caps Lock+A: the reader's, not the caret's.
    assert classify_key(vk, reader_key_held=True) is KeyKind.READING


@pytest.mark.parametrize("vk", [_INSERT, _CAPS])
def test_the_reader_key_itself_moves_nothing(vk: int) -> None:
    assert classify_key(vk, reader_key_held=False) is KeyKind.READING


def test_typing_and_backspace_are_ordinary_keys() -> None:
    assert classify_key(_A, reader_key_held=False) is KeyKind.OTHER
    assert classify_key(_BACK, reader_key_held=False) is KeyKind.OTHER


def test_the_reader_key_is_held_from_down_to_up() -> None:
    state = ReaderKeyState()
    assert not state.held(now=1.0)
    state.key_down(_INSERT, now=1.0)
    assert state.held(now=1.5)
    state.key_up(_INSERT)
    assert not state.held(now=1.6)


def test_other_keys_do_not_count_as_the_reader_key() -> None:
    state = ReaderKeyState()
    state.key_down(_UP, now=1.0)
    assert not state.held(now=1.0)


def test_windows_saying_it_is_down_is_enough() -> None:
    assert ReaderKeyState().held(now=1.0, windows_says=True)


def test_a_missed_key_up_does_not_last_for_ever() -> None:
    state = ReaderKeyState()
    state.key_down(_CAPS, now=1.0)
    assert not state.held(now=1.0 + READER_KEY_STALE_SECONDS + 0.1)


# -- a screen reader's copy of a key ---------------------------------------- #


def test_a_reinjected_copy_soon_after_the_physical_key_is_the_same_keystroke() -> None:
    echoes = EchoFilter()
    assert echoes.is_echo(_BACK, injected=False, now=10.000) is False
    assert echoes.is_echo(_BACK, injected=True, now=10.025) is True  # JAWS, 25 ms on


def test_each_physical_key_excuses_exactly_one_copy() -> None:
    echoes = EchoFilter()
    echoes.is_echo(_BACK, injected=False, now=10.0)
    assert echoes.is_echo(_BACK, injected=True, now=10.02) is True
    assert echoes.is_echo(_BACK, injected=True, now=10.04) is False


def test_held_down_repeats_pair_up_even_when_copies_lag() -> None:
    echoes = EchoFilter()
    echoes.is_echo(_BACK, injected=False, now=10.00)
    echoes.is_echo(_BACK, injected=False, now=10.03)
    assert echoes.is_echo(_BACK, injected=True, now=10.05) is True
    assert echoes.is_echo(_BACK, injected=True, now=10.08) is True


def test_a_late_copy_is_a_keystroke_of_its_own() -> None:
    echoes = EchoFilter()
    echoes.is_echo(_TAB, injected=False, now=10.0)
    assert echoes.is_echo(_TAB, injected=True, now=10.0 + ECHO_WINDOW_SECONDS + 0.05) is False


def test_a_different_key_is_never_a_copy() -> None:
    echoes = EchoFilter()
    echoes.is_echo(_BACK, injected=False, now=10.0)
    assert echoes.is_echo(_TAB, injected=True, now=10.02) is False


def test_an_injected_key_with_no_physical_one_counts() -> None:
    # A reader (or any tool) typing on its own: that is a real keystroke.
    assert EchoFilter().is_echo(_BACK, injected=True, now=10.0) is False


def test_without_a_screen_reader_nothing_is_ever_an_echo() -> None:
    echoes = EchoFilter()
    assert [echoes.is_echo(_BACK, injected=False, now=10.0 + i / 100) for i in range(5)] == [
        False
    ] * 5


def test_a_swallowed_key_has_no_copy_to_excuse() -> None:
    echoes = EchoFilter()
    echoes.is_echo(_TAB, injected=False, now=10.0)
    echoes.forget(_TAB)
    assert echoes.is_echo(_TAB, injected=True, now=10.02) is False


# -- the hook, as a thin caller --------------------------------------------- #

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows hook module")

_DOWN, _UPMSG = 0x0100, 0x0101


def _hook(monkeypatch: pytest.MonkeyPatch, *, focus: int = 0):  # type: ignore[no-untyped-def]
    from quill.core.abbreviations import AbbreviationLibrary
    from quill.platform.windows import expansion_hook
    from quill.platform.windows.foreground import ForegroundWindow

    hook = expansion_hook.ExpansionHook(
        lambda _match: None, lambda: AbbreviationLibrary(version=2, abbreviations=[])
    )
    window = ForegroundWindow(hwnd=5, process_name="outlook.exe", title="Message")
    monkeypatch.setattr(expansion_hook, "foreground_window_info", lambda: window)
    monkeypatch.setattr(expansion_hook, "_key_down", lambda _vk: False)
    monkeypatch.setattr(expansion_hook, "_async_key_down", lambda _vk: False)
    monkeypatch.setattr(expansion_hook, "_focused_control", lambda: focus)
    monkeypatch.setattr(expansion_hook, "_key_to_char", lambda _vk: "x")
    monkeypatch.setattr(hook, "_window_expands_for_itself", lambda _hwnd: False)
    monkeypatch.setattr(hook, "_is_editable", lambda: True)
    monkeypatch.setattr(expansion_hook._user32, "GetForegroundWindow", lambda: 5)
    hook._last_hwnd = 5
    hook._undo.expecting()
    hook._undo.record(
        abbreviation="btw ", expanded_text="by the way ", trailing_space=False, window_handle=5
    )
    return hook


def _press(hook, vk: int, *, injected: bool = False) -> bool:  # type: ignore[no-untyped-def]
    return hook._on_key(_DOWN, vk, injected=injected, ours=False)


@windows_only
def test_insert_up_arrow_keeps_the_undo(monkeypatch: pytest.MonkeyPatch) -> None:
    hook = _hook(monkeypatch)
    assert _press(hook, _INSERT) is False
    assert _press(hook, _UP) is False  # say current line
    hook._on_key(_UPMSG, _UP, injected=False, ours=False)
    hook._on_key(_UPMSG, _INSERT, injected=False, ours=False)
    assert hook._undo.armed
    assert _press(hook, _BACK) is True  # swallowed: the undo erases it all
    plan = hook._work.get_nowait()
    assert isinstance(plan, UndoPlan)
    assert plan.text == "btw " and plan.backspaces == len("by the way ")


@windows_only
def test_a_plain_arrow_still_cancels_the_undo(monkeypatch: pytest.MonkeyPatch) -> None:
    hook = _hook(monkeypatch)
    _press(hook, _UP)
    assert not hook._undo.armed
    assert _press(hook, _BACK) is False  # an ordinary Backspace


@windows_only
def test_typing_a_letter_cancels_the_undo(monkeypatch: pytest.MonkeyPatch) -> None:
    hook = _hook(monkeypatch)
    _press(hook, _A)
    assert _press(hook, _BACK) is False


@windows_only
def test_jaws_copy_of_the_backspace_is_not_a_second_one(monkeypatch: pytest.MonkeyPatch) -> None:
    hook = _hook(monkeypatch)
    hook._undo.interrupt()  # no undo: watch the buffer
    for _ in range(4):
        _press(hook, _A)
    assert hook._buffer.text() == "xxxx"
    _press(hook, _BACK)
    assert _press(hook, _BACK, injected=True) is False  # the copy passes through untouched
    assert hook._buffer.text() == "xxx"
    assert hook._work.empty()


@windows_only
def test_backspace_during_the_undo_is_held_and_pressed_after(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.platform.windows import text_injector

    pressed: list[int] = []
    monkeypatch.setattr(
        text_injector, "send_backspaces_checked", lambda count: pressed.append(count)
    )
    hook = _hook(monkeypatch)
    assert _press(hook, _BACK) is True
    plan = hook._work.get_nowait()
    assert _press(hook, _BACK) is True  # pressed again while the undo is typed
    assert hook._work.empty()  # never a second undo
    hook._finish_undo(plan)
    assert pressed == [1]
    assert not hook._undo.armed
    assert _press(hook, _BACK) is False  # and now Backspace is just Backspace


@windows_only
def test_undo_refuses_a_different_field(monkeypatch: pytest.MonkeyPatch) -> None:
    hook = _hook(monkeypatch, focus=70)
    hook._undo.expecting()
    hook._undo.record(
        abbreviation="btw ",
        expanded_text="by the way ",
        trailing_space=False,
        window_handle=5,
        focus_handle=70,
    )
    from quill.platform.windows import expansion_hook

    monkeypatch.setattr(expansion_hook, "_focused_control", lambda: 71)
    assert _press(hook, _BACK) is False


@windows_only
def test_our_own_typing_is_still_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    hook = _hook(monkeypatch)
    assert hook._on_key(_DOWN, _BACK, injected=True, ours=True) is False
    assert hook._undo.armed  # Inkwell's own Backspaces never take the undo


@windows_only
def test_extra_info_is_not_what_decides(monkeypatch: pytest.MonkeyPatch) -> None:
    # The filter keys on "injected, same key, moments later" -- JAWS's stamp
    # (_JAWS_EXTRA) is not consulted, so NVDA or another reader works the same.
    from quill.platform.windows import expansion_hook

    source = expansion_hook.__file__
    with open(source, encoding="utf-8") as handle:
        assert hex(_JAWS_EXTRA) not in handle.read().lower()
