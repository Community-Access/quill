"""AltGr characters reach the expansion buffer as the layout types them (#3418).

The hook asks ``ToUnicodeEx`` what a key types. With AltGr held, the key state
it passes must carry Ctrl and Alt, or a Polish layout answers AltGr+W with a
plain "w" and the buffer records text the user never typed. The layout here is
a fake that differs by modifier; a check against a real Polish layout is still
owed (it needs a person at the keyboard, not key injection).
"""

from __future__ import annotations

import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows hook module")

_VK_W = 0x57


class _FakeUser32:
    """Just enough of user32 for ``_key_to_char``: a Polish-like W key."""

    def __init__(self) -> None:
        self.states: list[bytes] = []

    def GetKeyboardState(self, ref: object) -> int:  # noqa: N802 - Win32 name
        return 1

    def GetKeyState(self, vk: int) -> int:  # noqa: N802
        return 0

    def MapVirtualKeyExW(self, vk: int, kind: int, layout: int) -> int:  # noqa: N802
        return 0x11

    def ToUnicodeEx(self, vk, scan, state_ref, buf, size, flags, layout) -> int:  # noqa: N802
        state = bytes(state_ref._obj)
        self.states.append(state)
        ctrl = state[0x11] & 0x80
        alt = state[0x12] & 0x80
        buf.value = "ł" if (ctrl and alt) else "w"
        return 1


def _install(monkeypatch: pytest.MonkeyPatch, held: set[int]) -> _FakeUser32:
    # The key decoding lives beside the hook (GATE-11); the hook re-exports it.
    from quill.platform.windows import expansion_keys

    fake = _FakeUser32()
    monkeypatch.setattr(expansion_keys, "_user32", fake)
    monkeypatch.setattr(expansion_keys, "_key_down", lambda vk: vk in held)
    monkeypatch.setattr(expansion_keys, "_foreground_keyboard_layout", lambda: 0x0415_0415)
    return fake


def test_altgr_key_resolves_to_the_altgr_character(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import expansion_hook

    # Windows reports AltGr as left Ctrl plus right Alt.
    fake = _install(monkeypatch, {0x11, 0xA2, 0x12, 0xA5})

    assert expansion_hook._key_to_char(_VK_W) == "ł"
    assert expansion_hook._is_altgr_char(_VK_W) is True
    state = fake.states[-1]
    for vk in (0x11, 0xA2, 0x12, 0xA5):
        assert state[vk] & 0x80, hex(vk)


def test_plain_key_is_resolved_without_stale_modifiers(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.platform.windows import expansion_hook

    fake = _install(monkeypatch, set())

    assert expansion_hook._key_to_char(_VK_W) == "w"
    assert not any(fake.states[-1][vk] & 0x80 for vk in (0x11, 0xA2, 0x12, 0xA5))
