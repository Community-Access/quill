"""An abbreviation typed as Unicode keystrokes expands (IW-SR-3, IW-TXT-5).

NVDA's braille input, on-screen keyboards and AAC programs send each character
as a Unicode keystroke (VK_PACKET, the character in scanCode). The layout
lookup answers nothing for one, so the buffer used to clear on every such key
and an abbreviation typed from a braille keyboard never expanded.
"""

from __future__ import annotations

import pytest

from quill.core.abbreviations import Abbreviation, AbbreviationLibrary

_WM_KEYDOWN = 0x0100
_VK_PACKET = 0xE7


def _hook(monkeypatch: pytest.MonkeyPatch, queued: list[object]):
    from quill.platform.windows import expansion_hook
    from quill.platform.windows.foreground import ForegroundWindow

    library = AbbreviationLibrary(
        version=2, abbreviations=[Abbreviation(id="1", abbreviation="btw", expansion="by the way")]
    )
    hook = expansion_hook.ExpansionHook(lambda _m: None, lambda: library)
    window = ForegroundWindow(hwnd=5, process_name="notepad.exe", title="Untitled")
    monkeypatch.setattr(expansion_hook, "foreground_window_info", lambda: window)
    monkeypatch.setattr(expansion_hook, "_key_down", lambda _vk: False)
    monkeypatch.setattr(expansion_hook, "_key_to_char", lambda _vk: None)  # no key types it
    monkeypatch.setattr(hook, "_window_expands_for_itself", lambda _hwnd: False)
    monkeypatch.setattr(hook, "_is_editable", lambda: True)
    monkeypatch.setattr(hook, "_reader_key_held", lambda: False)
    monkeypatch.setattr(hook._work, "put", queued.append)
    return hook


def test_a_braille_keyboards_unicode_keystrokes_expand(monkeypatch) -> None:
    queued: list[object] = []
    hook = _hook(monkeypatch, queued)
    swallowed = [
        hook._on_key(_WM_KEYDOWN, _VK_PACKET, injected=True, ours=False, scan=ord(c))
        for c in "btw "
    ]
    assert swallowed == [False, False, False, True]  # the space triggers, as typed
    assert len(queued) == 1 and queued[0].text == "by the way"


def test_inkwells_own_unicode_typing_is_still_ignored(monkeypatch) -> None:
    queued: list[object] = []
    hook = _hook(monkeypatch, queued)
    for c in "btw ":
        hook._on_key(_WM_KEYDOWN, _VK_PACKET, injected=True, ours=True, scan=ord(c))
    assert queued == []


def test_half_an_emoji_is_not_a_character() -> None:
    from quill.platform.windows.expansion_keys import packet_char

    assert packet_char(ord("é")) == "é"
    assert packet_char(0xD83D) is None
    assert packet_char(0) is None
