"""Where the person is: the focused File Explorer item, or the browser's address (IW-SEL-4).

Two read-only questions about the window in front, asked only when the person
presses the key for them:

* :func:`explorer_item_path` -- the full path of the item focused in a File
  Explorer window (or of the folder itself when nothing is focused), from
  Explorer's own Shell window list. Nothing is clicked or invoked.
* :func:`browser_address` -- the address in a browser's address bar, read
  through UI Automation from the edit box Edge, Chrome, Firefox and Brave give
  that bar. A password box is never read.

Both return ``None`` when the window is not one they know, so the caller says
so in words rather than copying something wrong.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

__all__ = [
    "ADDRESS_BAR_NAMES",
    "address_from_candidates",
    "browser_address",
    "explorer_item_path",
    "with_scheme",
]

#: The accessible names browsers give their address bar, folded.
ADDRESS_BAR_NAMES: tuple[str, ...] = (
    "address and search bar",
    "search or enter address",
    "search with google or enter address",
    "address bar",
    "address field",
)

_UIA_EDIT = 50004
_UIA_VALUE_PATTERN = 10002
_UIA_CONTROL_TYPE_PROPERTY = 30003
_TREE_SCOPE_DESCENDANTS = 4


def with_scheme(value: str) -> str:
    """A browser shows "example.org/page" without its scheme; give it back."""
    text = value.strip()
    if not text or " " in text:
        return text
    if "://" in text or text.startswith(("about:", "edge:", "chrome:", "file:")):
        return text
    return f"https://{text}" if "." in text.split("/", 1)[0] else text


def address_from_candidates(candidates: Iterable[tuple[str, str]]) -> str | None:
    """The address among ``(name, value)`` pairs of edit boxes, or ``None``.

    A box named as an address bar wins; otherwise the first value that looks
    like an address. Pure, so the choice is tested without a browser.
    """
    pairs = [(str(n or "").strip().casefold(), str(v or "").strip()) for n, v in candidates]
    for name, value in pairs:
        if value and any(name.startswith(bar) for bar in ADDRESS_BAR_NAMES):
            return with_scheme(value)
    for _name, value in pairs:
        if (
            value
            and " " not in value
            and ("://" in value or value.count(".") >= 1 and "/" in value)
        ):
            return with_scheme(value)
    return None


def explorer_item_path(hwnd: int, shell: Any = None) -> str | None:
    """The focused item's path in the File Explorer window *hwnd*, or the folder's."""
    try:
        if shell is None:
            import pythoncom
            import win32com.client

            pythoncom.CoInitialize()
            shell = win32com.client.Dispatch("Shell.Application")
        for window in shell.Windows():
            try:
                if int(window.HWND) != int(hwnd):
                    continue
                document = window.Document
                item = document.FocusedItem
                if item is not None and str(item.Path or ""):
                    return str(item.Path)
                return str(document.Folder.Self.Path) or None
            except Exception:  # noqa: BLE001 - a window that will not answer is skipped
                continue
    except Exception:  # noqa: BLE001 - no Shell, no answer
        return None
    return None


def browser_address(hwnd: int) -> str | None:
    """The address in the browser window *hwnd*, read through UI Automation."""
    try:
        from quill.platform.windows.screenshot_uia import automation

        with automation() as (client, module):
            root = client.ElementFromHandle(hwnd)
            condition = client.CreatePropertyCondition(_UIA_CONTROL_TYPE_PROPERTY, _UIA_EDIT)
            found = root.FindAll(_TREE_SCOPE_DESCENDANTS, condition)
            pairs: list[tuple[str, str]] = []
            for index in range(min(int(found.Length), 40)):
                element = found.GetElement(index)
                try:
                    if element.CurrentIsPassword:
                        continue
                    pattern = element.GetCurrentPattern(_UIA_VALUE_PATTERN)
                    value = pattern.QueryInterface(module.IUIAutomationValuePattern).CurrentValue
                    pairs.append((str(element.CurrentName or ""), str(value or "")))
                except Exception:  # noqa: BLE001 - one unreadable box is skipped
                    continue
            return address_from_candidates(pairs)
    except Exception:  # noqa: BLE001 - no UI Automation, no answer
        return None
