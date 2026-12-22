"""Accessibility scanner for UIA trees: capture what a screen reader would meet.

`scan_window` walks a window's UIA descendants and records, per element, the
control type, the accessible name, and whether it is keyboard focusable. The
records are the regression currency of the UI-automation suite:

- `unnamed_focusable(records)` — the axe-style failure list: anything a user
  can Tab to that has no accessible name is a bug, full stop.
- Snapshots of `summarize(records)` can be committed as baselines so a dialog
  quietly losing a label fails a test instead of a user.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass

#: Control types that are structural noise for name auditing (panes, separators).
_UNNAMED_OK = {"Pane", "Separator", "Group", "Custom", "TitleBar", "ScrollBar", "Thumb"}
#: Rows whose ``Text`` children are cells (see ``_is_blank_cell``).
_ROW_TYPES = {"ListItem", "DataItem"}


@dataclass(frozen=True, slots=True)
class A11yRecord:
    control_type: str
    name: str
    focusable: bool
    automation_id: str
    #: The parent's control type: a ``Text`` under a ``ListItem`` is a cell.
    parent_type: str = ""


def scan_window(window: object, *, max_elements: int = 400) -> list[A11yRecord]:
    """Walk ``window``'s UIA descendants into a flat, order-stable record list."""
    records: list[A11yRecord] = []
    try:
        descendants = window.descendants()  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001 - a vanished window scans as empty
        return records
    for element in descendants[:max_elements]:
        try:
            info = element.element_info
            try:
                parent = info.parent
                parent_type = str(parent.control_type or "") if parent is not None else ""
            except Exception:  # noqa: BLE001 - a parent that vanished is just unknown
                parent_type = ""
            records.append(
                A11yRecord(
                    control_type=str(info.control_type or ""),
                    name=str(info.name or "").strip(),
                    focusable=bool(getattr(info, "element", None) is not None)
                    and bool(element.is_keyboard_focusable()),
                    automation_id=str(getattr(info, "automation_id", "") or ""),
                    parent_type=parent_type,
                )
            )
        except Exception:  # noqa: BLE001 - stale elements are skipped, not fatal
            continue
    return records


def unnamed_focusable(records: list[A11yRecord]) -> list[A11yRecord]:
    """Keyboard-reachable elements with no accessible name — each one is a bug."""
    return [
        record
        for record in records
        if record.focusable
        and not record.name
        and record.control_type not in _UNNAMED_OK
        and not _is_blank_cell(record)
    ]


def _is_blank_cell(record: A11yRecord) -> bool:
    """A report-view row's empty column, not a control.

    A native list in report view exposes each column of a row as a ``Text``
    child of the ``ListItem``, named by what the cell holds and marked
    focusable. A cell with nothing in it -- the Time Left of a waiting job, or
    the seven other columns of Progress's "Nothing is running" row -- has no
    name because it has no content. Tab never stops on it (Tab reaches the
    list; arrows move by row), and the row it belongs to is still audited.
    """
    return record.control_type == "Text" and record.parent_type in _ROW_TYPES


def summarize(records: list[A11yRecord]) -> list[str]:
    """A speakable, diff-friendly one-line-per-element summary."""
    lines = []
    for record in records:
        focus = "focusable" if record.focusable else "static"
        where = f" in {record.parent_type}" if record.parent_type else ""
        lines.append(f"{record.control_type}: {record.name or '(unnamed)'} [{focus}]{where}")
    return lines


def focused_name() -> str:
    """The accessible name and type of whatever holds keyboard focus, anywhere."""
    from pywinauto.uia_defines import IUIA
    from pywinauto.uia_element_info import UIAElementInfo

    try:
        info = UIAElementInfo(IUIA().get_focused_element())
        return f"{info.name!r} ({info.control_type})"
    except Exception as exc:  # noqa: BLE001 - diagnostics only
        return f"(unknown: {exc})"


def focus_in(window: object) -> str:
    """The name of the focused element when it is inside *window*, else ``""``.

    Asks UIA for the focused element and walks up from it, rather than asking
    each descendant ``has_keyboard_focus()``: a native list's focused row is
    UIA's focused element while its own HasKeyboardFocus can still read false.
    """
    from pywinauto.uia_defines import IUIA
    from pywinauto.uia_element_info import UIAElementInfo

    handle = int(window.wrapper_object().handle)  # type: ignore[attr-defined]
    focused = UIAElementInfo(IUIA().get_focused_element())
    info = focused
    while info is not None:
        if info.handle and int(info.handle) == handle:
            return str(focused.name or "")
        info = info.parent
    return ""


def named(window: object, name: str, timeout: float = 5.0) -> object:
    """The descendant of *window* whose UIA **Name** is *name*.

    Not ``child_window(title=...)``: for an element with a Text pattern (a
    RichEdit ``Document``) pywinauto's ``title`` compares the element's
    document *text*, so a correctly named rich field can never match by name.
    """
    deadline = time.monotonic() + timeout
    while True:
        try:
            for element in window.descendants():  # type: ignore[attr-defined]
                if element.element_info.name == name:
                    return element
        except Exception:  # noqa: BLE001 - a window mid-build is retried
            pass
        if time.monotonic() >= deadline:
            held = "; ".join(summarize(scan_window(window)))
            raise AssertionError(f"nothing named {name!r} in the window: {held}")
        time.sleep(0.1)


def wait_focus(test: Callable[[], bool], what: str, timeout: float = 5.0) -> None:
    """Wait until *test* is true; failing, say where keyboard focus really is.

    pywinauto's ``wait_until`` fails with a bare "timed out", which says that a
    focus check failed and nothing about where focus went instead -- the one
    fact that tells a stale expectation from a real regression.
    """
    deadline = time.monotonic() + timeout
    while True:
        try:
            if test():
                return
        except Exception:  # noqa: BLE001 - an element mid-rebuild is retried
            pass
        if time.monotonic() >= deadline:
            raise AssertionError(f"focus never reached {what}; it is on {focused_name()}")
        time.sleep(0.1)
