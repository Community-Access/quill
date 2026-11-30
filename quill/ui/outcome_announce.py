"""Announce the real outcome of an action, once (fix family #3852).

The recurring defect: a handler runs an operation, ignores whether it worked,
and speaks the success sentence anyway ("Copied", "Keys saved", "Deleted").
``announce_result`` takes the outcome as an argument, so the success text
cannot be spoken after a failure, and a failure is spoken once in its own
words.  ``write_clipboard_text`` is the write counterpart to
``clipboard_retry.read_clipboard_text``: it reports whether the text really
reached the clipboard.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from quill.ui.clipboard_retry import with_clipboard_read_retry

CLIPBOARD_FAILED = "Could not copy to the clipboard. Try again."


def announce_result(
    announce: Callable[[str], object] | None,
    ok: bool,
    done_text: str,
    fail_text: str,
) -> bool:
    """Speak ``done_text`` if ``ok`` else ``fail_text``; never both. Returns ``ok``.

    An empty text is skipped, so a caller whose success is already voiced by
    focus can pass ``""`` for it and still have the failure spoken.
    """
    text = done_text if ok else fail_text
    if text and announce is not None:
        announce(text)
    return bool(ok)


def announce_keys_saved(announce: Callable[[str], object], saved: bool | None) -> None:
    """The Keyboard Manager's closing sentence; ``None`` (no report) counts as saved."""
    announce_result(
        announce,
        saved is not False,
        "Keys saved. Every window's menus have been rebuilt.",
        "Keys changed for this session but could not be saved. They will revert when closed.",
    )


def write_clipboard_text(wx: Any, text: str) -> bool:
    """Put ``text`` on the clipboard; True only if it was really written."""

    def _attempt() -> bool:
        clipboard = wx.TheClipboard
        if not clipboard.Open():
            return False
        try:
            return bool(clipboard.SetData(wx.TextDataObject(text)))
        finally:
            clipboard.Close()

    return with_clipboard_read_retry(wx, _attempt, surface_errors=False)
