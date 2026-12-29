"""Reading a key the way the application in front will: Quill Inkwell's hook.

Split from :mod:`quill.platform.windows.expansion_hook` under GATE-11: which
character a virtual key types on the foreground window's own layout (dead keys
and AltGr included), whether a key is down, and which control has the focus.
Windows-only, wx-free, and called from inside the low-level keyboard hook, so
nothing here may block.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes

__all__ = ["_async_key_down", "_focused_control", "_is_altgr_char", "_key_down", "_key_to_char"]

_user32 = ctypes.windll.user32

_VK_TAB = 0x09
_VK_RETURN = 0x0D
_VK_SHIFT = 0x10
_VK_CONTROL = 0x11
_VK_MENU = 0x12
_VK_CAPITAL = 0x14
_VK_SPACE = 0x20
_VK_LCONTROL = 0xA2  # left Ctrl -- how Windows reports AltGr's first half
_VK_RMENU = 0xA5  # right Alt -- AltGr's other half

_HIGH_BIT = 0x80


def _is_altgr_char(vk: int) -> bool:
    """Whether this key, with the modifiers currently held, types a character.

    Windows reports AltGr as left-Ctrl plus right-Alt, so a naive "any Ctrl or
    Alt means a command" rule throws away real typing on every layout that uses
    AltGr -- German, Polish, Spanish, Portuguese, the Nordic layouts, and more.
    The reliable test is to ask the layout itself: if right Alt is down and the
    key still resolves to a printable character, the user is typing, not
    invoking a command.
    """
    if not _key_down(_VK_RMENU):
        return False
    char = _key_to_char(vk)
    return char is not None and char.isprintable()


def _key_down(vk: int) -> bool:
    return bool(_user32.GetKeyState(vk) & 0x8000)


def _async_key_down(vk: int) -> bool:
    """Whether *vk* is physically down right now, whoever is reading it."""
    try:
        return bool(_user32.GetAsyncKeyState(vk) & 0x8000)
    except Exception:  # noqa: BLE001
        return False


# A Unicode keystroke: the character is in scanCode, not in any key. NVDA's
# braille input, on-screen keyboards and AAC programs type this way, and the
# layout lookup answers nothing for it, so without this an abbreviation typed
# from a braille keyboard never expanded (IW-SR-3, IW-TXT-5).
_VK_PACKET = 0xE7


def packet_char(scan: int) -> str | None:
    """The character a Unicode keystroke carries, or None for half an emoji."""
    if not 0 < scan <= 0xFFFF or 0xD800 <= scan <= 0xDFFF:
        return None  # a surrogate half is not a character an abbreviation holds
    return chr(scan)


def _key_to_char(vk: int) -> str | None:
    """The character *vk* produces right now, or None when it is not typing.

    Uses the foreground window's own keyboard layout, so a non-US layout
    expands the abbreviations its user actually types. A dead key (accents on
    many European layouts) returns None *and* is pushed back into the layout's
    state, so the accent the user is composing still reaches their application.
    """
    if vk == _VK_SPACE:
        return " "
    if vk == _VK_RETURN:
        return "\n"
    if vk == _VK_TAB:
        return "\t"

    layout = _foreground_keyboard_layout()
    state = (ctypes.c_ubyte * 256)()
    if not _user32.GetKeyboardState(ctypes.byref(state)):
        return None
    # GetKeyboardState reports the *hook thread's* view, which does not see the
    # modifiers of the thread actually typing; ask the system directly.
    state[_VK_SHIFT] = _HIGH_BIT if _key_down(_VK_SHIFT) else 0
    state[_VK_CAPITAL] = 0x01 if (_user32.GetKeyState(_VK_CAPITAL) & 0x0001) else 0
    # Ctrl and Alt likewise. AltGr must reach the layout as Ctrl+Alt, or it
    # answers with the key's unshifted letter (Polish AltGr+W gives "w", not
    # "l with stroke") and the buffer records text the user never typed (#3418).
    # Only AltGr gets here with a modifier down: a plain Ctrl or Alt chord is
    # treated as a command before this is asked.
    altgr = _HIGH_BIT if _key_down(_VK_RMENU) else 0
    for modifier in (_VK_CONTROL, _VK_LCONTROL, _VK_MENU, _VK_RMENU):
        state[modifier] = altgr

    scan = _user32.MapVirtualKeyExW(vk, 0, layout)  # MAPVK_VK_TO_VSC
    buf = ctypes.create_unicode_buffer(8)
    result = int(_user32.ToUnicodeEx(vk, scan, ctypes.byref(state), buf, 8, 0, layout))
    if result < 0:
        # A dead key. ToUnicodeEx has just consumed the layout's pending state,
        # so replay it to leave the composition exactly as it was.
        _user32.ToUnicodeEx(vk, scan, ctypes.byref(state), buf, 8, 0, layout)
        return None
    if result < 1:
        return None
    char = buf.value[0] if buf.value else ""
    if not char or not (char.isprintable() or char in ("\n", "\t")):
        return None
    return char


def _foreground_keyboard_layout() -> int:
    try:
        hwnd = _user32.GetForegroundWindow()
        thread_id = _user32.GetWindowThreadProcessId(hwnd, None) if hwnd else 0
        return int(_user32.GetKeyboardLayout(thread_id))
    except Exception:  # noqa: BLE001
        return 0


def _focused_control() -> int:
    """The focused control's handle in the foreground window, or 0."""
    try:
        from quill.platform.windows.text_target import focused_window_handle

        return focused_window_handle()
    except Exception:  # noqa: BLE001
        return 0
