"""Bounded UI Automation selection capture for external text operations.

The reader asks only the currently focused UIA element for its selection. It
never selects all, reads a document range, or stores a clipboard history. Any
provider or identity failure returns ``None`` so callers can refuse mutation.

Windows-only, wx-free.
"""

from __future__ import annotations

from typing import Any

from quill.core.external_text import SelectionSnapshot, TargetSnapshot

__all__ = ["capture_uia_selection"]

_UIA_TEXT_PATTERN = 10014
_MAX_SELECTION_CHARACTERS = 4096


def capture_uia_selection(
    target: TargetSnapshot,
    *,
    max_characters: int = _MAX_SELECTION_CHARACTERS,
) -> SelectionSnapshot | None:
    """Capture bounded selected text from the current UIA-focused element."""
    try:
        import comtypes.client  # noqa: PLC0415 - optional Windows dependency

        uia_module = comtypes.client.GetModule("UIAutomationCore.dll")
        automation = comtypes.client.CreateObject(
            "{ff48dba4-60ef-4201-aa87-54103eef594e}",
            interface=uia_module.IUIAutomation,
        )
        element = automation.GetFocusedElement()
        if element is None or not _belongs_to_target(element, target):
            return None
        pattern = _text_pattern(element.GetCurrentPattern(_UIA_TEXT_PATTERN), uia_module)
        if not pattern:
            return None
        ranges = pattern.GetSelection()
        if ranges is None or int(ranges.Length) < 1:
            return None
        text_range = ranges.GetElement(0)
        if text_range is None:
            return None
        limit = max(0, int(max_characters))
        selected_text = str(text_range.GetText(limit))
        revision = _runtime_revision(element)
        return SelectionSnapshot(
            source_target=target,
            selected_text=selected_text,
            revision=revision,
        )
    except Exception:  # noqa: BLE001
        return None


def _belongs_to_target(element: Any, target: TargetSnapshot) -> bool:
    native_handle = _as_int(_attribute(element, "CurrentNativeWindowHandle", 0))
    process_id = _as_int(_attribute(element, "CurrentProcessId", 0))
    if (
        target.window_handle
        and native_handle
        and not _inside_window(native_handle, target.window_handle)
    ):
        return False
    if target.control_id.startswith("hwnd:") and native_handle:
        if target.control_id != f"hwnd:{native_handle}":
            return False
    if target.process_id and process_id and target.process_id != process_id:
        return False
    automation_id = _as_text(_attribute(element, "CurrentAutomationId", ""))
    if target.control_id.startswith("automation:"):
        return target.control_id == "automation:" + automation_id
    return True


def _text_pattern(pattern: Any, uia_module: Any) -> Any:
    """*pattern* as ``IUIAutomationTextPattern``.

    comtypes hands ``GetCurrentPattern`` back as a bare ``IUnknown``, which has
    no ``GetSelection``: without the ``QueryInterface`` every real selection
    read raised, was swallowed, and came back as "no readable selection"
    (found by the on-screen check, PR #5108). An absent pattern is a NULL
    pointer, which is falsy rather than ``None``.
    """
    if not pattern:
        return None
    interface = getattr(uia_module, "IUIAutomationTextPattern", None)
    query = getattr(pattern, "QueryInterface", None)
    if interface is None or query is None:
        return pattern
    return query(interface)


def _inside_window(native_handle: int, window_handle: int) -> bool:
    """Whether *native_handle* is *window_handle* or one of its child windows.

    The target's ``window_handle`` is the foreground (top-level) window, while
    the focused element's own handle is usually a child: Word's document is a
    ``_WwG`` inside ``OpusApp``, Notepad's editor a ``RichEditD2DPT`` inside
    ``Notepad``. Comparing the two for equality refused every such selection
    ("The target did not provide a readable selection"), so Replace Selection
    never reached Word or Notepad (found by the on-screen check, PR #5108).
    """
    if native_handle == window_handle:
        return True
    return _root_window(native_handle) == window_handle


def _root_window(handle: int) -> int:
    """The top-level window that owns *handle* (``GetAncestor(GA_ROOT)``), or 0."""
    try:
        import ctypes  # noqa: PLC0415 - Windows-only

        user32 = ctypes.WinDLL("user32")
        get_ancestor = user32.GetAncestor
        get_ancestor.restype = ctypes.c_void_p
        get_ancestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        return int(get_ancestor(handle, 2) or 0)  # GA_ROOT
    except Exception:  # noqa: BLE001 - no answer is never "same window"
        return 0


def _runtime_revision(element: Any) -> str:
    try:
        values = element.GetRuntimeId()
        return "uia:" + ".".join(str(int(value)) for value in values or ())
    except Exception:  # noqa: BLE001
        return ""


def _attribute(value: Any, name: str, default: Any) -> Any:
    try:
        return getattr(value, name)
    except Exception:  # noqa: BLE001
        return default


def _as_int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _as_text(value: Any) -> str:
    return value if isinstance(value, str) else ""
