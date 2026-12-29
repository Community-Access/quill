"""Two-point selection and Table Capture, through UI Automation (IW-SEL-1, IW-SEL-2).

Two read-mostly questions about the program in front, asked only when the
person presses the key for them:

* **Marks** (:func:`mark_here`, :func:`text_between`, :func:`select_between`):
  the caret's place in the focused text -- an edit box, a Word document, a web
  page or a PDF, wherever the program gives UI Automation's text pattern -- is
  remembered as a mark. A second mark, later, in the same text, and the text
  between them can be read whole, or selected so Delete removes it. The mark
  is a UI Automation text range: it moves with the text, not with the screen.
* **Tables** (:func:`focused_table`): the table holding the focused cell, read
  through the grid and table patterns -- every cell's text, the column headers
  where the page marks them, and which cell has the focus.

A password box is never read: every element is checked for ``IsPassword``
first. Nothing is kept beyond the two marks, which Inkwell holds only until
the next mark replaces them. Windows-only, wx-free; every
failure is ``None`` so the caller says so in words.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from quill.core.inkwell_tools.tables import CapturedTable

__all__ = [
    "TextMark",
    "chord_virtual_keys",
    "focused_table",
    "mark_here",
    "select_between",
    "text_between",
    "type_chord",
]

_UIA_TEXT_PATTERN = 10014
_UIA_TEXT_PATTERN2 = 10024
_UIA_GRID_PATTERN = 10006
_UIA_GRID_ITEM_PATTERN = 10007
_UIA_TABLE_PATTERN = 10012
_ENDPOINT_START = 0
_ENDPOINT_END = 1
#: The most of the marked text that is read: a long article, not a book.
MAX_MARKED_CHARACTERS = 200_000
_MAX_PARENTS = 25
_MAX_CELLS = 5000


@dataclass(slots=True)
class TextMark:
    """One remembered place: the text it is in, and a range at the caret."""

    window: int
    pattern: Any
    caret: Any
    runtime_id: tuple[int, ...] = ()


_CLIENT: list[Any] = []


def _automation() -> tuple[Any, Any]:
    """The UI Automation client for this thread, made once and kept.

    Marks must outlive one call, so the client is not released between them
    (``screenshot_uia.automation`` uninitialises COM on the way out, which
    would leave a mark pointing at nothing).
    """
    if not _CLIENT:
        import comtypes
        import comtypes.client

        try:
            comtypes.CoInitialize()
        except OSError:
            pass  # already initialised on this thread, as the UI thread is
        module = comtypes.client.GetModule("UIAutomationCore.dll")
        client = comtypes.client.CreateObject(
            "{ff48dba4-60ef-4201-aa87-54103eef594e}", interface=module.IUIAutomation
        )
        _CLIENT.extend((client, module))
    return _CLIENT[0], _CLIENT[1]


def _as(pattern: Any, interface_name: str, module: Any) -> Any:
    if not pattern:
        return None
    interface = getattr(module, interface_name, None)
    query = getattr(pattern, "QueryInterface", None)
    return query(interface) if interface is not None and query is not None else pattern


def _is_password(element: Any) -> bool:
    try:
        return bool(element.CurrentIsPassword)
    except Exception:  # noqa: BLE001 - unknown is treated as a password
        return True


def _ancestors(client: Any, element: Any) -> list[Any]:
    """*element* and its parents, nearest first, up to a document's depth."""
    chain = [element]
    walker = client.ControlViewWalker
    current = element
    for _ in range(_MAX_PARENTS):
        try:
            current = walker.GetParentElement(current)
        except Exception:  # noqa: BLE001
            break
        if not current:
            break
        chain.append(current)
    return chain


def _text_of(client: Any, module: Any, element: Any) -> tuple[Any, Any] | None:
    """``(element, text pattern)`` for the nearest element that has one."""
    for candidate in _ancestors(client, element):
        try:
            raw = candidate.GetCurrentPattern(_UIA_TEXT_PATTERN)
        except Exception:  # noqa: BLE001
            continue
        pattern = _as(raw, "IUIAutomationTextPattern", module)
        if pattern:
            return candidate, pattern
    return None


def _caret_range(pattern: Any, element: Any, module: Any) -> Any:
    """A range at the caret: the text pattern's own caret, else the selection's start."""
    try:
        second = _as(
            element.GetCurrentPattern(_UIA_TEXT_PATTERN2), "IUIAutomationTextPattern2", module
        )
        if second:
            caret = second.GetCaretRange()
            found = caret[1] if isinstance(caret, tuple) else caret
            if found:
                return found
    except Exception:  # noqa: BLE001 - no TextPattern2: the selection says where
        pass
    ranges = pattern.GetSelection()
    if not ranges or int(ranges.Length) < 1:
        return None
    first = ranges.GetElement(0)
    if not first:
        return None
    caret = first.Clone()
    caret.MoveEndpointByRange(_ENDPOINT_END, first, _ENDPOINT_START)
    return caret


def mark_here(window: int) -> TextMark | None:
    """The caret's place in the focused text of *window*, or ``None``."""
    try:
        client, module = _automation()
        focused = client.GetFocusedElement()
        if not focused or _is_password(focused):
            return None
        found = _text_of(client, module, focused)
        if found is None:
            return None
        element, pattern = found
        caret = _caret_range(pattern, element, module)
        if caret is None:
            return None
        try:
            runtime = tuple(int(x) for x in element.GetRuntimeId())
        except Exception:  # noqa: BLE001
            runtime = ()
        return TextMark(window=window, pattern=pattern, caret=caret, runtime_id=runtime)
    except Exception:  # noqa: BLE001 - no UI Automation, no mark
        return None


def _span(start: TextMark, end: TextMark) -> Any:
    """A range from the earlier mark to the later, in the first mark's text."""
    first, second = start.caret, end.caret
    try:
        if first.CompareEndpoints(_ENDPOINT_START, second, _ENDPOINT_START) > 0:
            first, second = second, first
        span = first.Clone()
        span.MoveEndpointByRange(_ENDPOINT_END, second, _ENDPOINT_START)
        return span
    except Exception:  # noqa: BLE001 - the two marks are in different texts
        return None


def same_text(start: TextMark, end: TextMark) -> bool:
    """Whether both marks are in the same text (the same window and element)."""
    if start.window != end.window:
        return False
    if start.runtime_id and end.runtime_id:
        return start.runtime_id == end.runtime_id
    return _span(start, end) is not None


def text_between(start: TextMark, end: TextMark) -> str | None:
    """The text between two marks, exactly, or ``None`` when it cannot be read."""
    if not same_text(start, end):
        return None
    span = _span(start, end)
    if span is None:
        return None
    try:
        return str(span.GetText(MAX_MARKED_CHARACTERS))
    except Exception:  # noqa: BLE001
        return None


def select_between(start: TextMark, end: TextMark) -> bool:
    """Select the text between two marks, where the program lets it be selected."""
    span = _span(start, end) if same_text(start, end) else None
    if span is None:
        return False
    try:
        span.Select()
        return True
    except Exception:  # noqa: BLE001 - read-only text often refuses a selection
        return False


def _cell_text(cell: Any) -> str:
    if _is_password(cell):
        return ""
    try:
        name = str(cell.CurrentName or "")
    except Exception:  # noqa: BLE001
        name = ""
    return name


def focused_table() -> CapturedTable | None:
    """The table holding the focused cell, as text, or ``None`` outside a table."""
    try:
        client, module = _automation()
        focused = client.GetFocusedElement()
        if not focused:
            return None
        cell = None
        item = None
        for candidate in _ancestors(client, focused):
            raw = candidate.GetCurrentPattern(_UIA_GRID_ITEM_PATTERN)
            item = _as(raw, "IUIAutomationGridItemPattern", module)
            if item:
                cell = candidate
                break
        if item is None or cell is None:
            return None
        grid_element = item.CurrentContainingGrid
        grid = _as(
            grid_element.GetCurrentPattern(_UIA_GRID_PATTERN), "IUIAutomationGridPattern", module
        )
        if not grid:
            return None
        rows, columns = int(grid.CurrentRowCount), int(grid.CurrentColumnCount)
        if rows * columns > _MAX_CELLS or rows <= 0 or columns <= 0:
            return None
        table_rows = tuple(
            tuple(_cell_text(grid.GetItem(r, c)) for c in range(columns)) for r in range(rows)
        )
        headers: tuple[str, ...] = ()
        try:
            table = _as(
                grid_element.GetCurrentPattern(_UIA_TABLE_PATTERN),
                "IUIAutomationTablePattern",
                module,
            )
            if table:
                found = table.GetCurrentColumnHeaders()
                headers = tuple(_cell_text(found.GetElement(i)) for i in range(int(found.Length)))
        except Exception:  # noqa: BLE001 - a table without marked headers
            headers = ()
        return CapturedTable(table_rows, headers, int(item.CurrentRow), int(item.CurrentColumn))
    except Exception:  # noqa: BLE001 - no UI Automation, no table
        return None


_MODIFIER_VK = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10}
_KEYEVENTF_KEYUP = 0x0002


def chord_virtual_keys(chord: str) -> list[int] | None:
    """The virtual keys of *chord*, modifiers first: ``"Ctrl+F12"`` -> [0x11, 0x7B]."""
    parts = [p.strip() for p in chord.split("+") if p.strip()]
    if not parts:
        return None
    codes: list[int] = []
    for modifier in parts[:-1]:
        code = _MODIFIER_VK.get(modifier.lower())
        if code is None:
            return None
        codes.append(code)
    key = parts[-1]
    upper = key.upper()
    if upper.startswith("F") and upper[1:].isdigit() and 1 <= int(upper[1:]) <= 24:
        codes.append(0x6F + int(upper[1:]))
    elif len(key) == 1 and key.isascii() and key.isalnum():
        codes.append(ord(upper))
    elif len(key) == 1:
        from quill.ui.tray_hotkey import _punctuation_vk  # noqa: PLC2701 - the one layout table

        vk = _punctuation_vk(key)
        if vk is None:
            return None
        codes.append(vk)
    else:
        return None
    return codes


def type_chord(chord: str) -> bool:
    """Press *chord* once, as the person would: the Inkwell key typing itself."""
    codes = chord_virtual_keys(chord)
    if not codes:
        return False
    try:
        import ctypes

        user32 = ctypes.windll.user32
        for code in codes:
            user32.keybd_event(code, 0, 0, 0)
        for code in reversed(codes):
            user32.keybd_event(code, 0, _KEYEVENTF_KEYUP, 0)
        return True
    except Exception:  # noqa: BLE001 - not Windows
        return False
