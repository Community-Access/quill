"""Copy Path and Copy Web Address: where you are, on the clipboard (IW-SEL-4).

Two system-wide keys, none until chosen on the Keys page of Preferences:

* **Copy Path** -- in File Explorer, the full path of the focused file or
  folder (or of the folder itself when nothing is focused).
* **Copy Web Address** -- in a web browser, the address of the page.

Each reads the window in front when the key is pressed, copies one line of
text, and says what it copied, because nothing on screen changes. In any
other window it says so rather than copying something wrong. The reading is
:mod:`quill.platform.windows.focused_location`; this is only the command.
"""

from __future__ import annotations

from typing import Any

__all__ = ["InkwellLocationMixin"]

_EXPLORER_CLASSES = frozenset({"cabinetwclass", "explorewclass"})


class InkwellLocationMixin:
    """On ``QuillInkwellFrame`` (through the keys mixin): the two copy commands."""

    def _front_window(self) -> Any:
        from quill.platform.windows.foreground import foreground_window_info

        return foreground_window_info()

    def _copy_location(self, text: str | None, what: str, nowhere: str) -> None:
        from quill.ui.say_commands import set_clipboard_text

        if not text:
            self._announce(nowhere)  # type: ignore[attr-defined]
            return
        if set_clipboard_text(text):
            self._announce(f"Copied {what}: {text}")  # type: ignore[attr-defined]
        else:
            self._announce("The clipboard is busy. Try again in a moment.")  # type: ignore[attr-defined]

    def copy_focused_path(self) -> None:
        """The full path of what is focused in File Explorer, to the clipboard."""
        from quill.platform.windows.focused_location import explorer_item_path

        front = self._front_window()
        path = None
        if str(front.window_class or "").casefold() in _EXPLORER_CLASSES:
            path = explorer_item_path(front.hwnd)
        self._copy_location(
            path,
            "the path",
            "Copy Path works in File Explorer: focus a file or folder there first.",
        )

    def copy_web_address(self) -> None:
        """The address of the page in the browser in front, to the clipboard."""
        from quill.platform.windows.focused_location import browser_address

        front = self._front_window()
        address = browser_address(front.hwnd) if front.hwnd else None
        self._copy_location(
            address,
            "the web address",
            "Copy Web Address works in a web browser: the window in front has no address bar.",
        )
