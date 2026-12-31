"""The session log: what the probe itself saw, moment by moment.

A tester's answer says what the display showed. This log says what really
happened in the control at the same moment: every key pressed in a sample,
where the caret went, which line it landed on, what had focus, every message
sent and what the sender answered, and what the accessibility interface
reported for the control. Laid beside the answers it turns "braille was
blank" into "after Down Arrow the caret was on line 4, the control reported
that line as its text, and the display was blank".

Every event is written to disk at once and flushed, so a crash or a frozen
computer loses nothing. The same lines go into the report, step by step.

Only keys pressed inside a sample control are logged. Nothing typed in the
notes or setup boxes is recorded here.
"""

from __future__ import annotations

import contextlib
import ctypes
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path
from typing import Any

_VK_NAMES = {
    0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x1B: "Escape", 0x20: "Space",
    0x21: "Page Up", 0x22: "Page Down", 0x23: "End", 0x24: "Home",
    0x25: "Left Arrow", 0x26: "Up Arrow", 0x27: "Right Arrow", 0x28: "Down Arrow",
    0x2D: "Insert", 0x2E: "Delete",
}  # fmt: skip
_MODIFIER_VKS = {0x10, 0x11, 0x12, 0x14, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}

_ROLES = {
    0x09: "window", 0x0A: "client", 0x21: "list", 0x22: "list item", 0x23: "outline",
    0x29: "static text", 0x2A: "editable text", 0x2B: "push button", 0x2C: "check box",
    0x2D: "radio button", 0x2E: "combo box", 0x30: "progress bar", 0x33: "slider",
    0x34: "spin button", 0x0F: "document", 0x10: "pane", 0x14: "grouping", 0x18: "table",
    0x1E: "link", 0x25: "page tab",
}  # fmt: skip


def vk_name(vk: int) -> str:
    if vk in _VK_NAMES:
        return _VK_NAMES[vk]
    if 0x70 <= vk <= 0x87:
        return f"F{vk - 0x6F}"
    if 0x30 <= vk <= 0x39 or 0x41 <= vk <= 0x5A:
        return chr(vk)
    return f"key 0x{vk:02X}"


def is_modifier(vk: int) -> bool:
    return vk in _MODIFIER_VKS


def chord(vk: int, shift: bool, ctrl: bool, alt: bool) -> str:
    parts = [name for held, name in ((ctrl, "Ctrl"), (alt, "Alt"), (shift, "Shift")) if held]
    return "+".join([*parts, vk_name(vk)])


def accessible_facts(hwnd: int) -> dict[str, Any]:
    """What the control's accessibility interface (MSAA) reports for itself.

    A screen reader that does not read the control's text by window message
    reads it from here. A rich edit box with a partial accessibility object
    attached is known to report the role "client" and no value at all.
    """
    facts: dict[str, Any] = {}
    if sys.platform != "win32" or not hwnd:
        return facts
    try:
        import comtypes
        import comtypes.automation

        pointer = ctypes.POINTER(comtypes.automation.IDispatch)()
        oleacc = ctypes.oledll.oleacc
        oleacc.AccessibleObjectFromWindow(
            ctypes.c_void_p(hwnd),
            ctypes.c_uint32(0xFFFFFFFC),  # OBJID_CLIENT
            ctypes.byref(comtypes.automation.IDispatch._iid_),
            ctypes.byref(pointer),
        )
        get = comtypes.automation.DISPATCH_PROPERTYGET

        def ask(dispid: int) -> Any:
            try:
                return pointer.Invoke(dispid, 0, _invkind=get)
            except Exception as exc:  # noqa: BLE001 - "not supported" is the answer
                return f"(not answered: {type(exc).__name__})"

        role = ask(-5006)
        facts["acc_role"] = _ROLES.get(role, role) if isinstance(role, int) else role
        name = ask(-5003)
        facts["acc_name"] = name if name is not None else "(none)"
        value = ask(-5004)
        if isinstance(value, str):
            facts["acc_value_length"] = len(value)
            facts["acc_value_start"] = value[:40].replace("\r", "\\r").replace("\n", "\\n")
        else:
            facts["acc_value"] = "(none)" if value is None else value
        state = ask(-5008)
        facts["acc_state"] = f"0x{state:08X}" if isinstance(state, int) else state
    except Exception as exc:  # noqa: BLE001 - a fact we could not read is still a fact
        facts["acc_error"] = f"{type(exc).__name__}: {exc}"
    return facts


def focus_facts() -> str:
    """Class and handle of the window that really has keyboard focus now."""
    if sys.platform != "win32":
        return ""
    try:
        user32 = ctypes.windll.user32
        user32.GetFocus.restype = ctypes.c_void_p
        hwnd = user32.GetFocus()
        if not hwnd:
            return "no window in this tool has focus"
        buffer = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(ctypes.c_void_p(hwnd), buffer, 256)
        return f"{buffer.value} 0x{hwnd:X}"
    except Exception:  # noqa: BLE001
        return ""


class SessionLog:
    """One log file for one run of the probe."""

    #: Lines kept for one step in the report; the file on disk keeps them all.
    STEP_LINES = 400

    def __init__(self, folder: Path | None, *, name: str = "") -> None:
        self.started = time.monotonic()
        self.path: Path | None = None
        self._file: Any = None
        self.step_id = "-"
        self.timeline: list[str] = []
        self.dropped = 0
        self.errors = 0
        if folder is not None:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            with contextlib.suppress(OSError):
                self.path = folder / (name or f"braille-probe-log-{stamp}.txt")
                self._file = self.path.open("a", encoding="utf-8", newline="\r\n")
        self.raw(f"QUILL Braille and Speech Probe session log, started {datetime.now():%Y-%m-%d %H:%M:%S}")
        self.raw("Columns: seconds since start, step, kind, what happened.")

    def raw(self, text: str) -> None:
        if self._file is None:
            return
        with contextlib.suppress(Exception):
            self._file.write(text + "\n")
            self._file.flush()

    def event(self, kind: str, text: str) -> str:
        """Record one thing that happened. Returns the line, for the report."""
        seconds = time.monotonic() - self.started
        line = f"{seconds:9.3f}  {self.step_id:<4} {kind:<8} {text}"
        self.raw(line)
        if len(self.timeline) < self.STEP_LINES:
            self.timeline.append(f"{seconds:9.3f}  {kind:<8} {text}")
        else:
            self.dropped += 1
        return line

    def begin_step(self, step_id: str, title: str) -> None:
        self.step_id = step_id
        self.timeline = []
        self.dropped = 0
        self.event("step", f"shown: {title}")

    def end_step(self) -> list[str]:
        """The step's lines, and reset for the next one."""
        lines = self.timeline
        if self.dropped:
            lines = [*lines, f"           (and {self.dropped} more lines in the log file)"]
        self.timeline = []
        self.dropped = 0
        self.step_id = "-"
        return lines

    def facts(self, title: str, facts: dict[str, Any]) -> None:
        for key, value in facts.items():
            if isinstance(value, dict):
                self.event("fact", f"{title} {key}:")
                for inner, text in value.items():
                    self.event("fact", f"    {inner}: {text}")
            else:
                self.event("fact", f"{title} {key}: {value}")

    def error(self, where: str, exc: BaseException | None = None) -> None:
        self.errors += 1
        self.event("ERROR", where)
        if exc is not None:
            for line in traceback.format_exception(type(exc), exc, exc.__traceback__):
                for part in line.rstrip().splitlines():
                    self.event("ERROR", "  " + part)

    def close(self) -> None:
        self.raw(f"Log closed {datetime.now():%Y-%m-%d %H:%M:%S}. Errors: {self.errors}.")
        with contextlib.suppress(Exception):
            if self._file is not None:
                self._file.close()
        self._file = None
