"""Two ways an expansion is more than typed text: keys inside it, and formatting.

Split from :mod:`quill.ui.inkwell_expansion` (GATE-11); mixed into
:class:`~quill.ui.inkwell_expansion.InkwellExpansionMixin`.

* **Keys** (``${key:Tab}``, ``${wait:500}``, IW-TPL-15): an entry that presses
  keys never fires on its own, so :meth:`InkwellKeyTypingMixin._type_with_keys`
  is what Quick Insert calls -- off the UI thread, once the focus is back where
  the entry was chosen. Each piece of text is typed and each key pressed under
  :class:`quill.core.expansion.keys.KeyTypingGuard`: the window never changes,
  and the focus moves only because of the entry's own keys, or typing stops and
  says why. No Backspace undo is offered for such an entry.
* **Formatting** (``${bold}``, ``${link:...}``, lists): :func:`formatted_html`
  is the HTML pasted beside the plain text where the target takes formatting;
  everywhere else the plain-text fallback goes in as typed.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import wx

from quill.core.expansion.matcher import GlobalMatch

logger = logging.getLogger(__name__)

__all__ = ["KEY_SETTLE_S", "InkwellKeyTypingMixin", "formatted_html"]

#: How long a program is given to act on one of an entry's own keys (a Tab
#: moving the focus) before the next piece is checked and typed.
KEY_SETTLE_S = 0.1


def formatted_html(template: str, clipboard_text: str = "") -> str:
    """The HTML a formatted *template* pastes as, or ``""`` when it has no formatting.

    The variables are resolved as for the plain text, with the formatting
    marks kept for :func:`quill.core.expansion.formatting.to_html`. A single
    paragraph is pasted inline, so the target gains no paragraph break.
    """
    from quill.core.abbreviations import resolve_expansion
    from quill.core.expansion.formatting import has_formatting, to_html

    if not has_formatting(template):
        return ""
    marked, _cursor, _has_cursor = resolve_expansion(template, clipboard_text, keep_formatting=True)
    html = to_html(marked)
    if html.startswith("<p>") and html.endswith("</p>") and html.count("<p>") == 1:
        html = html[len("<p>") : -len("</p>")]
    return html


class InkwellKeyTypingMixin:
    """Formatted expansions and entries that press keys, on Inkwell's frame."""

    # From the frame and the expansion mixin.
    _announce: Callable[..., None]
    _clipboard_text: Callable[[], str]

    def _match_html(self, match: GlobalMatch) -> str:
        """The HTML to paste beside *match*'s plain text, or ``""``.

        Only an abbreviation with formatting and no ``${cursor}`` (the caret
        is placed by counting characters, which HTML does not keep).
        """
        if match.abbreviation is None or match.has_cursor:
            return ""
        template = match.template or ""
        if "${" not in template:
            return ""
        try:
            clip = self._clipboard_text() if "${clipboard}" in template else ""
            return formatted_html(template, clip)
        except Exception:  # noqa: BLE001 - formatting is a bonus; plain text still goes in
            logger.info("Formatted expansion fell back to plain text", exc_info=True)
            return ""

    # -- an entry that presses keys ------------------------------------------

    def _front_window_and_focus(self) -> tuple[int, int]:
        """The foreground window and its focused control now (0 when unknown)."""
        try:
            from quill.platform.windows.expansion_keys import _focused_control
            from quill.platform.windows.foreground import foreground_window_info

            return int(foreground_window_info().hwnd or 0), int(_focused_control() or 0)
        except Exception:  # noqa: BLE001
            return 0, 0

    def _send_text_segment(self, text: str) -> bool:
        from quill.platform.windows.text_injector import send_text_checked

        return bool(send_text_checked(text).complete)

    def _press_key(self, key: str, modifiers: tuple[str, ...]) -> bool:
        from quill.platform.windows.text_injector import send_key_checked

        return bool(send_key_checked(key, modifiers).complete)

    def _wait(self, seconds: float) -> None:
        import time

        time.sleep(seconds)

    def _type_with_keys(self, template: str, *, window: int, focus: int) -> bool:
        """Type an entry that presses keys (``${key:Tab}``, ``${wait:500}``). Blocking.

        Run it off the UI thread (a wait sleeps), with the focus already back
        in the place it was chosen for -- *window* and *focus*, captured then.
        *template* is the entry with its fields filled: each piece of text is
        resolved as an ordinary expansion, then typed; each key is pressed.
        Before every piece :class:`quill.core.expansion.keys.KeyTypingGuard`
        checks the window never changed and the focus moved only because of
        the entry's own keys; otherwise it stops and says why. Never offers a
        Backspace undo (IW-TPL-15). True when everything was typed.
        """
        from quill.core.abbreviations import resolve_expansion
        from quill.core.expansion.keys import (
            KeySegment,
            KeySyntaxError,
            KeyTypingGuard,
            TextSegment,
            split_segments,
        )

        try:
            segments = split_segments(template)
        except KeySyntaxError as error:
            wx.CallAfter(self._announce, f"Nothing was typed, because {error.args[0]}.")
            return False
        clip = self._clipboard_text() if "${clipboard}" in template else ""
        guard = KeyTypingGuard(window, focus)
        for segment in segments:
            stop = guard.check(*self._front_window_and_focus())
            if stop:
                wx.CallAfter(self._announce, stop)
                return False
            if isinstance(segment, TextSegment):
                text, _cursor, _has_cursor = resolve_expansion(segment.text, clip)
                landed = not text or self._send_text_segment(text)
            elif isinstance(segment, KeySegment):
                landed = self._press_key(segment.press.key, segment.press.modifiers)
                guard.after_key()
                self._wait(KEY_SETTLE_S)
            else:
                self._wait(segment.milliseconds / 1000)
                landed = True
            if not landed:
                wx.CallAfter(self._announce, "Stopped typing: Windows did not take all of it.")
                return False
        return True
