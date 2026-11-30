"""The expansion hook must not do heavy work for every keystroke (#2666).

The hook callback runs inside ``WH_KEYBOARD_LL``; Windows drops a hook that
overruns its budget. Reading the whole clipboard on every key (and asking another
process for its window title with no bound) is exactly that overrun.
"""

from __future__ import annotations

import sys

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary
from quill.core.expansion.matcher import match_buffer
from quill.core.expansion.ring_buffer import RingBuffer

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows hook module")


def _library(*entries: Abbreviation) -> AbbreviationLibrary:
    return AbbreviationLibrary(version=2, abbreviations=list(entries))


def _buffer(text: str) -> RingBuffer:
    buffer = RingBuffer()
    for char in text:
        buffer.push(char)
    return buffer


def test_clipboard_provider_is_not_called_when_nothing_matches() -> None:
    calls: list[int] = []
    library = _library(Abbreviation(id="1", abbreviation="sig", expansion="Regards"))

    match = match_buffer(_buffer("hello "), library, lambda: calls.append(1) or "x")

    assert match is None
    assert calls == []


def test_clipboard_provider_is_not_called_for_an_entry_that_ignores_it() -> None:
    calls: list[int] = []
    library = _library(Abbreviation(id="1", abbreviation="sig", expansion="Regards"))

    match = match_buffer(_buffer("sig "), library, lambda: calls.append(1) or "x")

    assert match is not None and match.text == "Regards"
    assert calls == []


def test_clipboard_provider_is_called_once_for_a_clipboard_entry() -> None:
    calls: list[int] = []
    library = _library(Abbreviation(id="2", abbreviation="pp", expansion="[${clipboard}]"))

    match = match_buffer(_buffer("pp "), library, lambda: calls.append(1) or "copied")

    assert match is not None and match.text == "[copied]"
    assert calls == [1]


def test_a_plain_string_clipboard_still_works() -> None:
    library = _library(Abbreviation(id="2", abbreviation="pp", expansion="[${clipboard}]"))

    match = match_buffer(_buffer("pp "), library, "copied")

    assert match is not None and match.text == "[copied]"


def test_hook_keystroke_never_reads_the_clipboard_unless_a_clipboard_entry_matched(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.platform.windows import expansion_hook
    from quill.platform.windows.foreground import ForegroundWindow

    reads: list[int] = []
    library = _library(Abbreviation(id="2", abbreviation="pp", expansion="[${clipboard}]"))
    hook = expansion_hook.ExpansionHook(
        lambda _match: None,
        lambda: library,
        get_clipboard_text=lambda: reads.append(1) or "copied",
    )
    window = ForegroundWindow(hwnd=5, process_name="notepad.exe", title="Untitled")
    monkeypatch.setattr(expansion_hook, "foreground_window_info", lambda: window)
    monkeypatch.setattr(expansion_hook, "_key_down", lambda _vk: False)
    monkeypatch.setattr(hook, "_window_expands_for_itself", lambda _hwnd: False)
    monkeypatch.setattr(hook, "_is_editable", lambda: True)
    typed = iter("hi ")
    monkeypatch.setattr(expansion_hook, "_key_to_char", lambda _vk: next(typed))

    for _ in range(3):
        assert hook._handle_key(0x41) is False

    assert reads == []  # three keystrokes, no match, the clipboard stayed closed

    hook._buffer.clear()
    typed = iter("pp ")
    monkeypatch.setattr(expansion_hook, "_key_to_char", lambda _vk: next(typed))
    results = [hook._handle_key(0x41) for _ in range(3)]

    assert results == [False, False, True]
    assert reads == [1]  # only the matched clipboard entry opened it


def test_window_title_read_is_bounded_and_never_uses_getwindowtextw(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from types import SimpleNamespace

    from quill.platform.windows import foreground

    def boom(*_args: object) -> int:
        raise AssertionError("GetWindowTextW waits on another process without a bound")

    fake_user32 = SimpleNamespace(
        GetForegroundWindow=lambda: 77,
        GetWindowTextW=boom,
        GetClassNameW=lambda _hwnd, _buf, _n: 0,
        GetWindowThreadProcessId=lambda _hwnd, _pid: 1,
    )
    monkeypatch.setattr(foreground, "_user32", fake_user32)
    monkeypatch.setattr(foreground, "_process_name", lambda _pid: "hung.exe")
    foreground._process_name_cache.clear()
    # A hung owner: SendMessageTimeout reports it did not answer.
    monkeypatch.setattr(foreground, "_send_message_timeout", lambda *_a: 0)

    info = foreground.foreground_window_info()

    assert info.hwnd == 77
    assert info.title == ""  # lost the title, kept the hook
    assert info.process_name == "hung.exe"


def test_process_name_is_cached_between_keystrokes(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import foreground

    lookups: list[int] = []
    monkeypatch.setattr(foreground, "_process_name", lambda pid: lookups.append(pid) or "a.exe")
    foreground._process_name_cache.clear()

    assert foreground._cached_process_name(9) == "a.exe"
    assert foreground._cached_process_name(9) == "a.exe"

    assert lookups == [9]
