"""Put a Rich Edit control back into rich text mode before RTF is loaded into it.

``SES_EMULATESYSEDIT``, the braille setting QUILL's editor has by default
(#616/#813), also switches RICHEDIT50W into ``TM_PLAINTEXT``. A control in that
mode accepts ``ITextDocument::Open`` with ``tomRTF``, reports no error, and is
left **empty**. So every rich load into QUILL's editor lost the document:
choosing Convert to Rich Text on a plain document deleted its text, and Ctrl+Z
could not bring it back (Kelly Ford, 2026-12-07, in the as-shipped editor).

``EM_SETTEXTMODE`` is refused unless the control is empty, so the text is taken
out first and handed back to the caller, which restores it if the load fails.
The emulation style itself survives the switch (measured: edit style bit still
set, text mode 42). QUILL Lite's editor has always been in rich text mode
(``RichEditDocument.set_text_mode``), which is why it never had this fault.

Windows only; everywhere else there is one mode and nothing to do.
"""

from __future__ import annotations

import ctypes
import sys

__all__ = ["enter_rich_text_mode", "is_plain_text_mode", "restore_text"]

_WM_USER = 0x0400
_EM_SETTEXTMODE = _WM_USER + 89
_EM_GETTEXTMODE = _WM_USER + 90
_TM_PLAINTEXT = 1
_TM_RICHTEXT = 2
_TM_MULTILEVELUNDO = 8
_TM_MULTICODEPAGE = 32


def _user32() -> object | None:
    if sys.platform != "win32":
        return None
    return ctypes.WinDLL("user32", use_last_error=True)


def is_plain_text_mode(hwnd: int) -> bool:
    """Whether the control at *hwnd* would discard RTF loaded into it."""
    user32 = _user32()
    if user32 is None or not hwnd:
        return False
    mode = int(user32.SendMessageW(int(hwnd), _EM_GETTEXTMODE, 0, 0))  # type: ignore[attr-defined]
    return bool(mode & _TM_PLAINTEXT)


def _get_text(user32: object, hwnd: int) -> str:
    length = int(user32.GetWindowTextLengthW(int(hwnd)))  # type: ignore[attr-defined]
    buffer = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(int(hwnd), buffer, length + 1)  # type: ignore[attr-defined]
    return buffer.value


def restore_text(hwnd: int, text: str) -> None:
    """Put *text* back into the control: a load that failed must not cost the document."""
    user32 = _user32()
    if user32 is not None and hwnd:
        user32.SetWindowTextW(int(hwnd), ctypes.c_wchar_p(text))  # type: ignore[attr-defined]


def enter_rich_text_mode(hwnd: int) -> str | None:
    """Switch a plain-text-mode control to rich text mode, ready for an RTF load.

    Returns the text the control held (the caller restores it with
    :func:`restore_text` if the load then fails), or ``None`` when nothing was
    changed: the control was already in rich text mode, or this is not Windows.
    If the control refuses the switch, its text is put straight back and
    ``None`` is returned, so the caller's load behaves as it did before.
    """
    user32 = _user32()
    if user32 is None or not hwnd or not is_plain_text_mode(hwnd):
        return None
    previous = _get_text(user32, hwnd)
    user32.SetWindowTextW(int(hwnd), ctypes.c_wchar_p(""))  # type: ignore[attr-defined]
    user32.SendMessageW(  # type: ignore[attr-defined]
        int(hwnd), _EM_SETTEXTMODE, _TM_RICHTEXT | _TM_MULTILEVELUNDO | _TM_MULTICODEPAGE, 0
    )
    if is_plain_text_mode(hwnd):
        restore_text(hwnd, previous)
        return None
    return previous
