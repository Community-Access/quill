"""Two ways Backspace undo went wrong, and the hook's other 1.0.0 hook-ups (IW-EXP-3).

* **A click in the same field.** Clicking elsewhere in the field the expansion
  went into moves the caret without changing the window or the focused
  control, so the next Backspace used to "undo" -- erasing text at the new
  caret. While an undo is armed the hook watches the mouse; a button going down
  ends the offer.
* **A refused undo ate the Backspace.** The hook swallows the Backspace that
  asks for an undo. When the undo was then refused, that keystroke was simply
  gone; now it is pressed back, where it was pressed, or nowhere.

No real hook is installed and nothing is typed: the Windows calls are faked.
"""

from __future__ import annotations

import sys

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.expansion.keystrokes import MOUSE_BUTTON_DOWN_MESSAGES, is_mouse_click
from quill.core.expansion.undo import UndoPlan, UndoTracker, still_in_place

_WM_MOUSEMOVE, _WM_LBUTTONDOWN, _WM_LBUTTONUP = 0x0200, 0x0201, 0x0202
_WM_RBUTTONDOWN, _WM_MBUTTONDOWN, _WM_MOUSEWHEEL, _WM_XBUTTONDOWN = 0x0204, 0x0207, 0x020A, 0x020B


# -- the pure rules ------------------------------------------------------------ #


@pytest.mark.parametrize(
    "message", [_WM_LBUTTONDOWN, _WM_RBUTTONDOWN, _WM_MBUTTONDOWN, _WM_XBUTTONDOWN]
)
def test_a_button_going_down_is_a_click(message: int) -> None:
    assert is_mouse_click(message)
    assert message in MOUSE_BUTTON_DOWN_MESSAGES


@pytest.mark.parametrize("message", [_WM_MOUSEMOVE, _WM_LBUTTONUP, _WM_MOUSEWHEEL, 0x0100])
def test_moving_scrolling_and_letting_go_are_not(message: int) -> None:
    assert not is_mouse_click(message)


def test_the_plan_carries_the_field_it_was_armed_in() -> None:
    undo = UndoTracker()
    undo.expecting()
    undo.record(
        abbreviation="btw ",
        expanded_text="by the way ",
        trailing_space=False,
        window_handle=5,
        focus_handle=70,
    )
    plan = undo.take_undo(window_handle=5, focus_handle=70)
    assert plan is not None and plan.focus_handle == 70


def test_still_in_place_is_the_same_window_and_field() -> None:
    plan = UndoPlan(backspaces=3, text="btw", window_handle=5, focus_handle=70)
    assert still_in_place(plan, window_handle=5, focus_handle=70)
    assert still_in_place(plan, window_handle=5, focus_handle=0)  # unknown does not block
    assert not still_in_place(plan, window_handle=6, focus_handle=70)
    assert not still_in_place(plan, window_handle=5, focus_handle=71)


# -- the hook, faked ------------------------------------------------------------ #

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows hook module")

_DOWN = 0x0100
_BACK = 0x08


def _hook(monkeypatch: pytest.MonkeyPatch, *, library: AbbreviationLibrary | None = None):  # type: ignore[no-untyped-def]
    from quill.platform.windows import expansion_hook
    from quill.platform.windows.foreground import ForegroundWindow

    lib = library or AbbreviationLibrary(version=2, abbreviations=[])
    hook = expansion_hook.ExpansionHook(lambda _match: None, lambda: lib)
    posted: list[int] = []
    monkeypatch.setattr(hook, "_post", posted.append)
    window = ForegroundWindow(hwnd=5, process_name="outlook.exe", title="Message")
    monkeypatch.setattr(expansion_hook, "foreground_window_info", lambda: window)
    monkeypatch.setattr(expansion_hook, "_key_down", lambda _vk: False)
    monkeypatch.setattr(expansion_hook, "_async_key_down", lambda _vk: False)
    monkeypatch.setattr(expansion_hook, "_focused_control", lambda: 70)
    monkeypatch.setattr(expansion_hook, "_key_to_char", lambda _vk: "x")
    monkeypatch.setattr(hook, "_window_expands_for_itself", lambda _hwnd: False)
    monkeypatch.setattr(hook, "_is_editable", lambda: True)
    monkeypatch.setattr(expansion_hook._user32, "GetForegroundWindow", lambda: 5)
    hook._last_hwnd = 5
    return hook, posted


def _arm(hook) -> None:  # type: ignore[no-untyped-def]
    hook._undo.expecting()
    hook.note_expansion(abbreviation="btw ", expanded_text="by the way ", trailing_space=False)


@windows_only
def test_arming_the_undo_starts_watching_the_mouse(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import expansion_hook

    hook, posted = _hook(monkeypatch)
    _arm(hook)
    assert hook._undo.armed
    assert posted == [expansion_hook._WM_WATCH_MOUSE]


@windows_only
def test_an_expansion_overtaken_by_typing_watches_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    hook, posted = _hook(monkeypatch)
    hook._undo.expecting()
    hook._undo.interrupt()  # a key while it was typed
    hook.note_expansion(abbreviation="btw ", expanded_text="by the way ", trailing_space=False)
    assert posted == []


@windows_only
def test_a_click_ends_the_undo_so_backspace_is_only_backspace(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.platform.windows import expansion_hook

    hook, posted = _hook(monkeypatch)
    _arm(hook)
    hook._buffer.push("a")
    hook._on_mouse(_WM_LBUTTONDOWN)
    assert not hook._undo.armed
    assert hook._buffer.text() == ""
    assert posted[-1] == expansion_hook._WM_UNWATCH_MOUSE
    assert hook._on_key(_DOWN, _BACK, injected=False, ours=False) is False  # not swallowed
    assert hook._work.empty()


@windows_only
def test_moving_the_pointer_keeps_the_undo(monkeypatch: pytest.MonkeyPatch) -> None:
    hook, _posted = _hook(monkeypatch)
    _arm(hook)
    for message in (_WM_MOUSEMOVE, _WM_MOUSEWHEEL, _WM_LBUTTONUP):
        hook._on_mouse(message)
    assert hook._undo.armed
    assert hook._on_key(_DOWN, _BACK, injected=False, ours=False) is True


@windows_only
def test_the_mouse_hook_is_only_in_while_armed(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import expansion_hook

    calls: list[str] = []
    monkeypatch.setattr(
        expansion_hook._user32,
        "SetWindowsHookExW",
        lambda kind, *_a: calls.append(f"set:{kind}") or 99,
    )
    monkeypatch.setattr(
        expansion_hook._user32,
        "UnhookWindowsHookEx",
        lambda handle: calls.append(f"unhook:{handle}") or 1,
    )
    hook, _posted = _hook(monkeypatch)
    hook._watch_mouse()
    hook._watch_mouse()  # already in: not twice
    assert calls == [f"set:{expansion_hook._WH_MOUSE_LL}"]
    hook._unwatch_mouse()
    hook._unwatch_mouse()
    assert calls == [f"set:{expansion_hook._WH_MOUSE_LL}", "unhook:99"]
    assert hook._mouse_handle is None


@windows_only
def test_a_refused_undo_gives_the_backspace_back(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import text_injector

    pressed: list[int] = []
    monkeypatch.setattr(text_injector, "send_backspaces_checked", pressed.append)
    hook, _posted = _hook(monkeypatch)
    _arm(hook)
    assert hook._on_key(_DOWN, _BACK, injected=False, ours=False) is True
    plan = hook._work.get_nowait()
    hook._finish_undo(plan, refused=True)
    assert pressed == [1]


@windows_only
def test_the_worker_replays_when_on_undo_says_no(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import text_injector

    pressed: list[int] = []
    monkeypatch.setattr(text_injector, "send_backspaces_checked", pressed.append)
    hook, _posted = _hook(monkeypatch)
    hook._on_undo = lambda _plan: False
    _arm(hook)
    hook._on_key(_DOWN, _BACK, injected=False, ours=False)
    hook._work.put(None)
    hook._run_worker()
    assert pressed == [1]


@windows_only
def test_an_undo_that_applied_presses_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import text_injector

    pressed: list[int] = []
    monkeypatch.setattr(text_injector, "send_backspaces_checked", pressed.append)
    for answer in (True, None):  # None: a caller that returns nothing
        hook, _posted = _hook(monkeypatch)
        hook._on_undo = lambda _plan, a=answer: a
        _arm(hook)
        hook._on_key(_DOWN, _BACK, injected=False, ours=False)
        hook._work.put(None)
        hook._run_worker()
    assert pressed == []


@windows_only
def test_a_refused_undo_presses_nothing_in_another_field(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import expansion_hook, text_injector

    pressed: list[int] = []
    monkeypatch.setattr(text_injector, "send_backspaces_checked", pressed.append)
    hook, _posted = _hook(monkeypatch)
    _arm(hook)
    hook._on_key(_DOWN, _BACK, injected=False, ours=False)
    plan = hook._work.get_nowait()
    monkeypatch.setattr(expansion_hook, "_focused_control", lambda: 71)
    hook._finish_undo(plan, refused=True)
    assert pressed == []


# -- Expand Word and the password probe ------------------------------------------ #


@windows_only
def test_expand_word_finds_a_trigger_that_starts_with_punctuation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    entry = Abbreviation(id="1", abbreviation=":sig", expansion="Best, Sam", triggers="manual")
    hook, _posted = _hook(
        monkeypatch, library=AbbreviationLibrary(version=2, abbreviations=[entry])
    )
    queued: list[object] = []
    hook._work.put = queued.append  # type: ignore[method-assign]
    for char in "hi :sig":
        hook._buffer._buf.append(char)  # straight in: no probe, no clock
    hook._buffer._last = hook._buffer._clock()

    assert hook.expand_now() is True
    (match,) = queued
    assert match.text == "Best, Sam" and match.backspace_count == 4  # type: ignore[attr-defined]


@windows_only
def test_expand_word_after_a_space_expands_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    entry = Abbreviation(id="1", abbreviation="sig", expansion="Best, Sam")
    hook, _posted = _hook(
        monkeypatch, library=AbbreviationLibrary(version=2, abbreviations=[entry])
    )
    hook._buffer._buf.extend("sig ")
    hook._buffer._last = hook._buffer._clock()
    assert hook.expand_now() is False


@windows_only
def test_the_buffer_asks_whether_the_focus_is_a_password_box() -> None:
    from quill.platform.windows import expansion_hook
    from quill.platform.windows.password_focus import focus_is_password

    hook = expansion_hook.ExpansionHook(
        lambda _m: None, lambda: AbbreviationLibrary(version=2, abbreviations=[])
    )
    assert hook._buffer._probe is focus_is_password
