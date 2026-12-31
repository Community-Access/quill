"""QUILL Braille and Speech Probe.

A wizard that shows one control at a time, tells the tester exactly which keys
to press, and asks what speech said and what the braille display showed. At the
end it writes one report that can be copied or saved and sent back.

It exists because "braille does not follow the arrow keys in Quill Weather"
could not be settled by reading code: the answer depends on the screen reader,
its version, the display and the exact native control. Every kind of control
the QUILL family uses is here, in every style combination it uses, plus the
family's own wrapped controls (``quill_cases.py``) built from the real code.

Run from source:  python tools/braille_probe/braille_probe.py
Self-test:        python tools/braille_probe/braille_probe.py --selftest out.txt
"""

from __future__ import annotations

import contextlib
import ctypes
import json
import os
import platform
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

import wx
import wx.adv

import probelog
from checks import (
    AFTER_MESSAGE_CHOICES,
    BRAILLE_CHOICES,
    CHECKS,
    GOOD_AFTER,
    GOOD_BRAILLE,
    GOOD_SPEECH,
    NEUTRAL,
    NOT_ANSWERED,
    SPEECH_CHOICES,
    is_good,
)

APP_NAME = "QUILL Braille and Speech Probe"
VERSION = "1.5.0"

#: Round five (1.5.0): the decision set. It finds out why rich edit boxes are
#: blank in JAWS braille (a bare box, then one ingredient of QUILL's at a time)
#: and compares the four candidate editor surfaces side by side. Run it once
#: for each DPI mode on the setup page, and once for each screen reader.
DECISION_IDS = (
    "M02", "B01", "B02", "B03", "B04", "B05", "B07", "B08", "B09",
    "Q01", "Q07", "Q08", "K01", "K02", "K04",
)  # fmt: skip
DECISION = "Decision set: 15 steps, about 10 minutes (start here)"

#: Every other open concern in braille.md: messages, structure, read-only
#: boxes, the smaller faults each beside a candidate fix, braille files and
#: large files. The JAWS script (setting C) is in none of these.
CONCERN_PREFIXES = ("B", "K", "X", "H", "R", "P", "Z")
CONCERN_EXTRA_IDS = (
    "M02", "M14", "M15", "M16", "M18", "M19", "D01", "D02", "T02", "T09", "T10",
    "L02", "C05", "Q01", "Q07", "Q08", "Q10", "Q11", "Q23", "M11", "Q05",
)  # fmt: skip
CONCERNS = "Concerns set: every open question (about 90 minutes; stop and resume any time)"

#: Round four (1.4.0), kept so an earlier run can be repeated exactly.
CHECK_IDS = ("M02", "M04", "Q01", "Q07", "Q08", "Q14")
CHECK = "Rich edit check from version 1.4: 6 steps"

#: The steps worth repeating after version 1.0.0.
RETEST_IDS = (
    "T01", "T02", "T05", "T08", "G01", "G02", "G04", "G05", "M02", "M04", "M05", "M18",
    "Q01", "Q02", "Q05", "Q10", "Q14", "Q16", "Q20", "C08",
)  # fmt: skip
RETEST = "Retest set from version 1.2 (about 15 minutes)"
REPORT_FORMAT = 2

DPI_MODES = {
    "permonitor": "Per-monitor aware (as the QUILL apps are today)",
    "unaware": "Not DPI aware (Windows scales the window)",
    "system": "System aware",
}
_DPI_CONTEXT = {"unaware": -1, "system": -2, "permonitor": -4}
_dpi_mode = "permonitor"

#: Setup answers worth remembering between runs, so a second run (another DPI
#: mode, another screen reader) starts with the display already filled in.
_REMEMBERED = (
    "Braille display", "Display cells", "Display connection", "Braille output",
    "Flash messages", "Name or contact",
)  # fmt: skip

READERS = ["JAWS", "NVDA", "Narrator", "Other", "None"]

_CITIES = ["Phoenix", "Tucson", "Seattle", "Denver", "Boston", "Austin", "Chicago", "Miami"]
_SKIES = ["sunny", "cloudy", "light rain", "windy", "clear", "foggy", "snow showers", "hazy"]


def sample_lines(count: int = 30) -> list[str]:
    """Numbered lines, each different, so the tester can tell which one is shown."""
    lines = []
    for number in range(1, count + 1):
        city = _CITIES[number % len(_CITIES)]
        sky = _SKIES[(number * 3) % len(_SKIES)]
        lines.append(f"Line {number} of {count}. {city}: {sky}, {50 + number} degrees.")
    if count >= 20:
        lines[6] = (
            "Line 7 of 30. This line is long on purpose so that it wraps: a winter storm "
            "warning remains in effect from six this evening until noon tomorrow for the "
            "northern valleys and the foothills above four thousand feet."
        )
        lines[11] = "Line 12 of 30. A link: https://example.com/forecast and then more words."
        lines[14] = "Line 15 of 30. Symbols: café, 72°F, 5 – 10 mph, “quoted”."
        lines[19] = "Line 20 of 30. Tab\tseparated\tcolumns."
    return lines


def sample_text(count: int = 30) -> str:
    return "\n".join(sample_lines(count))


TEXT_STEPS = (
    "1. Press Tab to move to the sample text.\n"
    "2. Press Down Arrow five times, then Up Arrow twice. You should be on line 4.\n"
    "3. Press Ctrl+End, then Ctrl+Home.\n"
    "4. Press Right Arrow a few times, then Ctrl+Right Arrow a few times.\n"
    "After each key, compare what speech says and what the display shows with the "
    "line you expect. Every line starts with its number."
)

LINE_STEPS = (
    "1. Press Tab to move to the sample field.\n"
    "2. Press Home, then Right Arrow five times, then Ctrl+Right Arrow twice, then End.\n"
    "After each key, compare what speech says and where the display puts its cursor."
)

LIST_STEPS = (
    "1. Press Tab to move to the sample list.\n"
    "2. Press Down Arrow five times, then Up Arrow twice, then End, then Home.\n"
    "3. Type the letter D to jump to a row that starts with it.\n"
    "After each key, compare what speech says and what the display shows with the row "
    "you expect."
)


# --------------------------------------------------------------------- model


@dataclass
class Scenario:
    """One step of the wizard: a control, what to do with it, what to ask."""

    id: str
    group: str
    title: str
    what: str
    steps: str
    build: Callable[[BuildContext], Any]
    core: bool = False
    readers: tuple[str, ...] = ()  # empty: every reader
    after_message: bool = False  # ask the extra "after the message" question
    expect: str = ""
    checks: tuple[str, ...] = ()  # extra fixed-choice questions, keys of checks.CHECKS


@dataclass
class Observed:
    """What the probe itself saw, independent of what the tester reports."""

    focus_count: int = 0
    keys: int = 0
    nav_keys: int = 0
    caret_moves: int = 0
    last_position: int = -1
    last_line: int = -1
    selection_changes: int = 0
    #: The sample cannot report its keys to the probe (a web page, a dialog).
    unwatched: bool = False
    actions: list[str] = field(default_factory=list)


@dataclass
class Result:
    speech: str = NOT_ANSWERED
    braille: str = NOT_ANSWERED
    after: str = NOT_ANSWERED
    notes: str = ""
    checks: dict[str, str] = field(default_factory=dict)
    seconds: float = 0.0
    visits: int = 0
    native: dict[str, Any] = field(default_factory=dict)
    accessible: dict[str, Any] = field(default_factory=dict)
    timeline: list[str] = field(default_factory=list)
    observed: dict[str, Any] = field(default_factory=dict)
    build_error: str = ""


_NAV_KEYS = {
    wx.WXK_UP,
    wx.WXK_DOWN,
    wx.WXK_LEFT,
    wx.WXK_RIGHT,
    wx.WXK_HOME,
    wx.WXK_END,
    wx.WXK_PAGEUP,
    wx.WXK_PAGEDOWN,
}


def native_info(window: Any) -> dict[str, Any]:
    """The Win32 facts about *window* a screen reader keys its behaviour on."""
    info: dict[str, Any] = {"wx_class": type(window).__name__}
    with contextlib.suppress(Exception):
        info["wx_style"] = f"0x{window.GetWindowStyleFlag():08X}"
        info["wx_name"] = window.GetName()
    if sys.platform != "win32":
        return info
    try:
        hwnd = window.GetHandle()
        user32 = ctypes.windll.user32
        buffer = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(ctypes.c_void_p(hwnd), buffer, 256)
        info["win32_class"] = buffer.value
        info["win32_style"] = (
            f"0x{user32.GetWindowLongW(ctypes.c_void_p(hwnd), -16) & 0xFFFFFFFF:08X}"
        )
        info["win32_exstyle"] = (
            f"0x{user32.GetWindowLongW(ctypes.c_void_p(hwnd), -20) & 0xFFFFFFFF:08X}"
        )
        # A composite (spin box, search box, picker) is a wrapper window: the
        # control the screen reader really lands on is one of its children, or
        # for a spin button its buddy edit box, which is a sibling.
        children: list[str] = []
        proto = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

        def collect(child: int, _param: int) -> bool:
            user32.GetClassNameW(ctypes.c_void_p(child), buffer, 256)
            children.append(buffer.value)
            return True

        user32.EnumChildWindows(ctypes.c_void_p(hwnd), proto(collect), 0)
        if children:
            info["child_classes"] = "+".join(children)
        if info["win32_class"] == "msctls_updown32":
            user32.SendMessageW.restype = ctypes.c_void_p
            buddy = user32.SendMessageW(ctypes.c_void_p(hwnd), 0x046A, 0, 0)  # UDM_GETBUDDY
            if buddy:
                user32.GetClassNameW(ctypes.c_void_p(buddy), buffer, 256)
                info["buddy_class"] = buffer.value
    except Exception as exc:  # noqa: BLE001 - a fact we could not read is still a fact
        info["win32_error"] = str(exc)
    return info


class BuildContext:
    """What a scenario's ``build`` function gets to make its control with."""

    def __init__(self, host: ProbeFrame, parent: wx.Window, sizer: wx.Sizer) -> None:
        self.host = host
        self.parent = parent
        self.sizer = sizer
        self.observed = Observed()
        self.facts: dict[str, Any] = {}
        self.focus_target: wx.Window | None = None
        self._timers: list[wx.CallLater] = []
        #: Keys a step handles itself: (key name such as "F7", shift) -> handler.
        self.keys: dict[tuple[str, bool], Callable[[], None]] = {}
        self.surface: Any = None
        self.log = host.log

    # -- layout helpers -------------------------------------------------------

    def label(self, text: str = "Sample &text:") -> wx.StaticText:
        """A label created just before its control, which is what names it."""
        static = wx.StaticText(self.parent, label=text)
        self.sizer.Add(static, 0, wx.TOP | wx.LEFT | wx.RIGHT, 8)
        return static

    def group_box(self, title: str, *, inside: bool) -> None:
        """Put what follows in a titled group box.

        *inside* makes the controls children of the box itself, which is what
        ``StaticBoxSizer.GetStaticBox()`` parenting does; otherwise the box is
        drawn around controls that stay children of the page.
        """
        sizer = wx.StaticBoxSizer(wx.VERTICAL, self.parent, title)
        self.sizer.Add(sizer, 1, wx.EXPAND | wx.ALL, 8)
        self.sizer = sizer
        if inside:
            self.parent = sizer.GetStaticBox()
        self.facts["group_box"] = "children of the box" if inside else "beside the box"

    def add(self, control: wx.Window, *, grow: bool = False, watch: bool = True) -> wx.Window:
        flag = wx.ALL | (wx.EXPAND if grow else 0)
        self.sizer.Add(control, 1 if grow else 0, flag, 8)
        if self.focus_target is None:
            self.focus_target = control
        if watch:
            self.watch(control)
        return control

    def action(self, text: str, handler: Callable[[], None]) -> wx.Button:
        """A button that does something to the control under test."""
        button = wx.Button(self.parent, label=text)
        button.Bind(wx.EVT_BUTTON, lambda _e: self._run_action(text, handler))
        self.sizer.Add(button, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        return button

    def _run_action(self, text: str, handler: Callable[[], None]) -> None:
        self.observed.actions.append(f"{datetime.now():%H:%M:%S} {text.replace('&', '')}")
        self.log.event("action", text.replace("&", ""))
        try:
            handler()
        except Exception as exc:  # noqa: BLE001 - record it; the wizard must go on
            self.observed.actions.append(f"  failed: {exc!r}")
            self.log.error(f"action failed: {text.replace('&', '')}", exc)

    def on_key(self, name: str, handler: Callable[[], None], *, shift: bool = False) -> None:
        """Let this step answer a function key, whatever kind of sample has focus."""
        self.keys[(name, shift)] = handler

    def run_key(self, name: str, shift: bool) -> bool:
        handler = self.keys.get((name, shift))
        if handler is None:
            return False
        self.log.event("stepkey", ("Shift+" if shift else "") + name)
        try:
            handler()
        except Exception as exc:  # noqa: BLE001
            self.log.error(f"step key {name} failed", exc)
        return True

    def make(self, kind: str, *, lines: int = 8, grow: bool = True, **options: Any) -> Any:
        """Build a candidate surface (see ``surfaces``), add it and watch it."""
        import surfaces

        def native_key(vk: int, shift: bool, ctrl: bool, alt: bool) -> bool:
            if ctrl or alt or not 0x70 <= vk <= 0x7B:
                return False
            if (f"F{vk - 0x6F}", shift) not in self.keys:
                return False
            wx.CallAfter(self.run_key, f"F{vk - 0x6F}", shift)
            return True

        def native_event(what: str, value: int) -> None:
            if what == "focus":
                self.observed.focus_count += 1
                self.log.event("focus", f"sample has focus ({surface.class_name()})")
                return
            if probelog.is_modifier(value):
                return
            user32 = ctypes.windll.user32
            held = [bool(user32.GetKeyState(key) & 0x8000) for key in (0x10, 0x11, 0x12)]
            self.observed.keys += 1
            if 0x21 <= value <= 0x28:
                self.observed.nav_keys += 1
            self._log_key(probelog.chord(value, *held), surface)

        surface = surfaces.create(
            self.parent, kind, on_key=native_key, on_event=native_event, **options
        )
        return self.adopt(surface, lines=lines, grow=grow)

    def adopt(self, surface: Any, *, lines: int = 8, grow: bool = True, add: bool = True) -> Any:
        """Make *surface* this step's sample: sized, placed, watched and logged."""
        self.surface = surface
        window = surface.window
        if add:
            window.SetMinSize((-1, window.GetCharHeight() * lines + 12))
            self.sizer.Add(window, 1 if grow else 0, wx.ALL | (wx.EXPAND if grow else 0), 8)
        if self.focus_target is None:
            self.focus_target = window
        self.facts["surface"] = surface.kind
        self.facts["surface_class"] = surface.class_name()
        if surface.kind in ("rich50", "wxplain"):
            self.watch(window)
        return surface

    def _log_key(self, name: str, surface: Any) -> None:
        """One line for one key: where the caret is now and what is under it."""
        try:
            start, end = surface.get_selection()
            line, column = surface.line_column()
            text = surface.line_text(line)
        except Exception as exc:  # noqa: BLE001
            self.log.event("key", f"{name}  (caret could not be read: {exc!r})")
            return
        if end != self.observed.last_position:
            if self.observed.last_position != -1:
                self.observed.caret_moves += 1
            self.observed.last_position = end
            self.observed.last_line = line + 1
        chosen = f" selected={abs(end - start)}" if end != start else ""
        shown = text if len(text) <= 60 else text[:57] + "..."
        self.log.event(
            "key", f"{name:<22} caret={end} line {line + 1} column {column + 1}{chosen} | {shown}"
        )

    def send(self, method: str, text: str) -> str:
        """Send a message by a named bridge. The bridge logs it and remembers it."""
        import bridges

        answer = bridges.send(method, text)
        self.observed.actions.append(f"{datetime.now():%H:%M:%S} {answer}")
        return answer

    def later(self, milliseconds: int, call: Callable[[], None]) -> None:
        def guarded() -> None:
            try:
                call()
            except Exception as exc:  # noqa: BLE001
                self.observed.actions.append(f"  failed: {exc!r}")
                self.log.error("a timed action failed", exc)

        self._timers.append(wx.CallLater(milliseconds, guarded))

    def refocus(self) -> None:
        """Put focus back on the control under test (after pressing a button)."""
        if self.focus_target is not None:
            self.focus_target.SetFocus()

    def note(self, text: str) -> None:
        self.observed.actions.append(f"{datetime.now():%H:%M:%S} {text}")
        self.log.event("note", text)

    def cancel_timers(self) -> None:
        for timer in self._timers:
            with contextlib.suppress(Exception):
                timer.Stop()
        self._timers.clear()

    # -- observation ----------------------------------------------------------

    def watch(self, control: wx.Window) -> None:
        """Count focus, keys and caret or selection moves on *control*."""
        observed = self.observed

        log = self.log
        pending: list[str] = []

        def on_focus(event: wx.Event) -> None:
            observed.focus_count += 1
            log.event("focus", f"sample has focus ({type(control).__name__})")
            event.Skip()

        def on_key_down(event: wx.KeyEvent) -> None:
            observed.keys += 1
            if event.GetKeyCode() in _NAV_KEYS:
                observed.nav_keys += 1
            raw = event.GetRawKeyCode()
            if not probelog.is_modifier(raw):
                pending.append(
                    probelog.chord(raw, event.ShiftDown(), event.ControlDown(), event.AltDown())
                )
                # After the control has acted on the key, not before.
                wx.CallAfter(flush)
            event.Skip()

        def flush() -> None:
            if not pending or not control:
                pending.clear()
                return
            name = pending.pop(0)
            pending.clear()
            if self.surface is not None and self.surface.window is control:
                self._log_key(name, self.surface)
            elif isinstance(control, wx.TextCtrl):
                try:
                    position = control.GetInsertionPoint()
                    start, end = control.GetSelection()
                    answer = control.PositionToXY(position)
                    line, column = int(answer[-1]), int(answer[-2])
                    text = control.GetLineText(line) if control.IsMultiLine() else control.GetValue()
                    shown = text if len(text) <= 60 else text[:57] + "..."
                    chosen = f" selected={abs(end - start)}" if end != start else ""
                    log.event(
                        "key",
                        f"{name:<22} caret={position} line {line + 1} column {column + 1}"
                        f"{chosen} | {shown}",
                    )
                except Exception as exc:  # noqa: BLE001
                    log.event("key", f"{name}  (caret could not be read: {exc!r})")
            else:
                log.event("key", f"{name:<22} {_control_state(control)}")

        def on_key_up(event: wx.KeyEvent) -> None:
            event.Skip()
            getter = getattr(control, "GetInsertionPoint", None)
            if not callable(getter):
                return
            try:
                position = int(getter())
            except Exception:  # noqa: BLE001
                return
            if position != observed.last_position:
                if observed.last_position != -1:
                    observed.caret_moves += 1
                observed.last_position = position
                to_xy = getattr(control, "PositionToXY", None)
                if callable(to_xy):
                    with contextlib.suppress(Exception):
                        answer = to_xy(position)
                        observed.last_line = int(answer[-1]) + 1

        def on_select(event: wx.Event) -> None:
            observed.selection_changes += 1
            event.Skip()
            wx.CallAfter(lambda: control and log.event("change", _control_state(control)))

        control.Bind(wx.EVT_SET_FOCUS, on_focus)
        control.Bind(wx.EVT_KEY_DOWN, on_key_down)
        control.Bind(wx.EVT_KEY_UP, on_key_up)
        for binder in (
            wx.EVT_LISTBOX,
            wx.EVT_CHOICE,
            wx.EVT_COMBOBOX,
            wx.EVT_LIST_ITEM_FOCUSED,
            wx.EVT_TREE_SEL_CHANGED,
            wx.EVT_CHECKBOX,
            wx.EVT_SLIDER,
            wx.EVT_SPINCTRL,
        ):
            with contextlib.suppress(Exception):
                control.Bind(binder, on_select)


def _control_state(control: Any) -> str:
    """What a non-text sample holds now: its row, value or state."""
    for getter in ("GetStringSelection", "GetValue", "GetLabel"):
        call = getattr(control, getter, None)
        if not callable(call):
            continue
        with contextlib.suppress(Exception):
            value = call()
            if isinstance(control, wx.ListCtrl):
                break
            return f"{type(control).__name__} {getter[3:].lower()}={value!r}"
    if isinstance(control, wx.ListCtrl):
        with contextlib.suppress(Exception):
            row = control.GetFocusedItem()
            return f"ListCtrl row {row + 1}: {control.GetItemText(row)!r}"
    if isinstance(control, wx.TreeCtrl):
        with contextlib.suppress(Exception):
            return f"TreeCtrl item {control.GetItemText(control.GetSelection())!r}"
    return type(control).__name__


# ---------------------------------------------------------------- environment


def _file_version(path: str) -> str:
    try:
        size = ctypes.windll.version.GetFileVersionInfoSizeW(path, None)
        if not size:
            return ""
        data = ctypes.create_string_buffer(size)
        ctypes.windll.version.GetFileVersionInfoW(path, 0, size, data)
        pointer = ctypes.c_void_p()
        length = ctypes.c_uint()
        ctypes.windll.version.VerQueryValueW(
            data, "\\", ctypes.byref(pointer), ctypes.byref(length)
        )
        if not pointer.value:
            return ""
        fixed = (ctypes.c_uint32 * 13).from_address(pointer.value)
        most, least = fixed[2], fixed[3]
        return f"{most >> 16}.{most & 0xFFFF}.{least >> 16}.{least & 0xFFFF}"
    except Exception:  # noqa: BLE001
        return ""


def running_readers() -> dict[str, str]:
    """Screen readers running now: name -> "path (version)"."""
    found: dict[str, str] = {}
    if sys.platform != "win32":
        return found
    wanted = {"jfw.exe": "JAWS", "nvda.exe": "NVDA", "narrator.exe": "Narrator"}
    try:
        import ctypes.wintypes as wt

        psapi = ctypes.windll.psapi
        kernel32 = ctypes.windll.kernel32
        ids = (wt.DWORD * 4096)()
        needed = wt.DWORD()
        psapi.EnumProcesses(ctypes.byref(ids), ctypes.sizeof(ids), ctypes.byref(needed))
        for index in range(needed.value // ctypes.sizeof(wt.DWORD)):
            handle = kernel32.OpenProcess(0x1000, False, ids[index])
            if not handle:
                continue
            try:
                buffer = ctypes.create_unicode_buffer(1024)
                size = wt.DWORD(1024)
                if kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(size)):
                    name = os.path.basename(buffer.value).lower()
                    if name in wanted and wanted[name] not in found:
                        version = _file_version(buffer.value)
                        found[wanted[name]] = f"{buffer.value} ({version or 'version unknown'})"
            finally:
                kernel32.CloseHandle(handle)
    except Exception as exc:  # noqa: BLE001
        found["detection error"] = str(exc)
    return found


def environment() -> dict[str, Any]:
    env: dict[str, Any] = {
        "probe_version": VERSION,
        "report_format": REPORT_FORMAT,
        "windows": platform.platform(),
        "python": sys.version.split()[0],
        "wxpython": wx.version(),
        "frozen": bool(getattr(sys, "frozen", False)),
        "readers_running": running_readers(),
    }
    env["dpi_mode"] = _dpi_mode
    env.update(dpi_facts())
    with contextlib.suppress(Exception):
        env["display_scale_percent"] = round(wx.Display(0).GetScaleFactor() * 100)
    with contextlib.suppress(Exception):
        import locale

        env["locale"] = locale.getlocale()[0]
    with contextlib.suppress(Exception):
        import bridges

        env["bridges"] = bridges.describe()
        import jaws_setting

        env["jaws_braille_setting"] = jaws_setting.state()
    return env


# -------------------------------------------------------------------- report


def flags(scenario: Scenario, result: Result) -> list[str]:
    """Where the probe's own record does not fit the answers given."""
    out: list[str] = []
    if not _answered(result):
        return out
    seen = result.observed or {}
    if seen.get("unwatched"):
        pass
    elif not seen.get("keys") and not seen.get("actions") and not seen.get("selection_changes"):
        out.append("answered, but no key was pressed in the sample")
    elif seen.get("nav_keys", 0) >= 3 and not seen.get("caret_moves") and "last_position" in seen:
        if seen.get("last_position", -1) != -1:
            out.append("arrow keys were pressed but the caret never moved")
    if result.braille in GOOD_BRAILLE:
        for key in ("cell_start", "cursor_on_char"):
            if is_good(key, result.checks.get(key, "")) is False:
                out.append(f"braille was marked correct, but {key} was not: check this step")
    return out


def is_problem(scenario: Scenario, result: Result) -> bool:
    if result.build_error:
        return True
    if any(is_good(key, value) is False for key, value in result.checks.items()):
        return True
    if result.speech not in GOOD_SPEECH | NEUTRAL:
        return True
    if result.braille not in GOOD_BRAILLE | NEUTRAL:
        return True
    return scenario.after_message and result.after not in GOOD_AFTER | NEUTRAL


def build_report(
    setup: dict[str, str],
    env: dict[str, Any],
    scenarios: list[Scenario],
    results: dict[str, Result],
) -> str:
    out: list[str] = []
    out.append(f"{APP_NAME} report")
    out.append(f"Probe version {VERSION}, written {datetime.now():%Y-%m-%d %H:%M}")
    out.append("")
    out.append("TESTER")
    for key, value in setup.items():
        out.append(f"  {key}: {value or '(blank)'}")
    out.append("")
    out.append("COMPUTER")
    for key, value in env.items():
        if isinstance(value, dict):
            out.append(f"  {key}:")
            for inner, text in value.items() or {"(none)": ""}.items():
                out.append(f"    {inner}: {text}")
        else:
            out.append(f"  {key}: {value}")
    out.append("")
    answered = [s for s in scenarios if _answered(results.get(s.id))]
    problems = [s for s in scenarios if s.id in results and is_problem(s, results[s.id])]
    out.append("SUMMARY")
    out.append(
        f"  Steps shown: {len(scenarios)}. Answered: {len(answered)}. Problems: {len(problems)}."
    )
    if problems:
        out.append("  Problems, most important first to read:")
        for scenario in problems:
            result = results[scenario.id]
            bits = []
            if result.build_error:
                bits.append("could not be built")
            if result.speech not in GOOD_SPEECH | NEUTRAL:
                bits.append(f"speech: {result.speech}")
            if result.braille not in GOOD_BRAILLE | NEUTRAL:
                bits.append(f"braille: {result.braille}")
            if scenario.after_message and result.after not in GOOD_AFTER | NEUTRAL:
                bits.append(f"after message: {result.after}")
            for key, value in result.checks.items():
                if is_good(key, value) is False:
                    bits.append(f"{CHECKS[key].label}: {value}")
            out.append(f"    {scenario.id} {scenario.title} -- {'; '.join(bits)}")
    flagged = [(s, flags(s, results[s.id])) for s in scenarios if s.id in results]
    flagged = [(s, found) for s, found in flagged if found]
    if flagged:
        out.append("  To double-check (the tool's own record does not fit the answer):")
        for scenario, found in flagged:
            out.append(f"    {scenario.id} {scenario.title} -- {'; '.join(found)}")
    out.append("")
    import decisions

    out.extend(decisions.decisions_lines(results, setup, env, {s.id for s in scenarios}))
    out.append("")
    out.append("EVERY STEP")
    group = ""
    for scenario in scenarios:
        result = results.get(scenario.id, Result())
        if scenario.group != group:
            group = scenario.group
            out.append("")
            out.append(f"== {group} ==")
        out.append("")
        out.append(f"{scenario.id}  {scenario.title}")
        out.append(f"  Control: {scenario.what}")
        if result.build_error:
            out.append(f"  COULD NOT BE BUILT: {result.build_error}")
        out.append(f"  Speech:  {result.speech}")
        out.append(f"  Braille: {result.braille}")
        if scenario.after_message:
            out.append(f"  After the message: {result.after}")
        for key in scenario.checks:
            out.append(f"  {CHECKS[key].label}: {result.checks.get(key, NOT_ANSWERED)}")
        if result.notes.strip():
            out.append(f"  Notes: {result.notes.strip()}")
        for found in flags(scenario, result):
            out.append(f"  DOUBLE-CHECK: {found}")
        if result.native:
            out.append("  Native: " + ", ".join(f"{k}={v}" for k, v in result.native.items()))
        if result.accessible:
            out.append(
                "  Accessibility interface: "
                + ", ".join(f"{k}={v}" for k, v in result.accessible.items())
            )
        observed = dict(result.observed)
        actions = observed.pop("actions", [])
        if observed:
            out.append("  Seen by the probe: " + ", ".join(f"{k}={v}" for k, v in observed.items()))
        for line in actions:
            out.append(f"    {line}")
        out.append(f"  Time on step: {result.seconds:.0f} seconds over {result.visits} visit(s)")
        if result.timeline:
            out.append("  Timeline (seconds since the tool started, what happened):")
            for line in result.timeline:
                out.append(f"    {line}")
    out.append("")
    out.append("MACHINE-READABLE COPY (please leave this in when you send the report)")
    out.append("-----BEGIN QUILL PROBE JSON-----")
    payload = {
        "format": REPORT_FORMAT,
        "version": VERSION,
        "written": datetime.now().isoformat(timespec="seconds"),
        "setup": setup,
        "environment": env,
        "results": {
            s.id: {"title": s.title, "group": s.group, **results.get(s.id, Result()).__dict__}
            for s in scenarios
        },
        "decisions": [
            {"concern": v.concern.id, "claim": v.concern.claim, "verdict": v.verdict,
             "detail": v.detail}
            for v in decisions.decide(results, setup, env, {s.id for s in scenarios})
        ],
    }
    out.append(json.dumps(payload, indent=1, default=str))
    out.append("-----END QUILL PROBE JSON-----")
    return "\r\n".join(out) + "\r\n"


def _answered(result: Result | None) -> bool:
    return result is not None and (
        result.speech != NOT_ANSWERED
        or result.braille != NOT_ANSWERED
        or any(value != NOT_ANSWERED for value in result.checks.values())
        or bool(result.notes.strip())
    )


def reports_dir() -> Path:
    base = Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Documents"
    if not base.is_dir():
        base = Path.home()
    folder = base / "QUILL Braille Probe"
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError:
        # Documents can be read-only (Controlled Folder Access, a broken
        # OneDrive redirect). A windowed app that dies here dies silently.
        import tempfile

        folder = Path(tempfile.gettempdir()) / "QUILL Braille Probe"
        folder.mkdir(parents=True, exist_ok=True)
    return folder


# -------------------------------------------------------------------- wizard


class ProbeFrame(wx.Frame):
    """One window; its page is rebuilt for each step."""

    def __init__(
        self,
        all_scenarios: list[Scenario],
        *,
        state_path: Path | None = None,
        offer_resume: bool = True,
        log: probelog.SessionLog | None = None,
    ) -> None:
        super().__init__(None, title=APP_NAME)
        self.log = log or probelog.SessionLog(None)
        self._resume_offered = not offer_resume
        self._old_page: wx.Window | None = None
        self.all_scenarios = all_scenarios
        self.scenarios: list[Scenario] = []
        self.results: dict[str, Result] = {}
        self.setup: dict[str, str] = {}
        self.env = environment()
        if self.log.path is not None:
            self.env["log_file"] = str(self.log.path)
        self.log.facts("computer", self.env)
        with contextlib.suppress(Exception):
            import bridges

            bridges.on_send = lambda method, text, answer: self.log.event(
                "message", f"{method}: {text!r} -> {answer}"
            )
        self.index = -2  # -2 welcome, -1 setup, 0..n-1 steps, n finish
        self.context: BuildContext | None = None
        self.page: wx.Window | None = None
        self._entered = 0.0
        self._report_path: Path | None = None
        self._widgets: dict[str, Any] = {}
        self._state_path = state_path or reports_dir() / "in-progress.json"
        self._remember_path = self._state_path.with_name("last-setup.json")
        if offer_resume:
            with contextlib.suppress(Exception):
                kept = json.loads(self._remember_path.read_text(encoding="utf-8"))
                self.setup = {key: str(kept[key]) for key in _REMEMBERED if kept.get(key)}
        self.CreateStatusBar(2)
        self.SetStatusText("Ready", 0)
        self._build_menu()
        self._root = wx.BoxSizer(wx.VERTICAL)
        self.SetSizer(self._root)
        area = wx.Display(0).GetClientArea()
        self.SetSize(min(area.width, self.FromDIP(1000)), min(area.height, self.FromDIP(820)))
        self.CentreOnScreen()
        self.Bind(wx.EVT_CLOSE, self._on_close)
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)
        self._show_welcome()

    def _on_char_hook(self, event: wx.KeyEvent) -> None:
        """F6 leaves the sample for the questions; Shift+F6 goes into the sample.

        A sample that keeps Tab for itself also swallows access keys, so a
        tester had no way out of it. The hook runs before the sample sees the
        key, whatever the sample is.
        """
        code = event.GetKeyCode()
        plain = not (event.ControlDown() or event.AltDown())
        if plain and code != wx.WXK_F6 and wx.WXK_F1 <= code <= wx.WXK_F12:
            name = f"F{code - wx.WXK_F1 + 1}"
            if self.context is not None and self.context.run_key(name, event.ShiftDown()):
                return
        if code == wx.WXK_F6 and plain:
            if event.ShiftDown():
                target = self.context.focus_target if self.context is not None else None
            else:
                target = self._widgets.get("speech")
            if target is not None:
                target.SetFocus()
                return
        event.Skip()

    # -- menu -------------------------------------------------------------------

    def _build_menu(self) -> None:
        bar = wx.MenuBar()
        file_menu = wx.Menu()
        save = file_menu.Append(wx.ID_SAVE, "&Save Report So Far\tCtrl+S")
        copy = file_menu.Append(wx.ID_ANY, "&Copy Report So Far\tCtrl+Shift+C")
        folder = file_menu.Append(wx.ID_ANY, "Open Reports and Logs &Folder\tCtrl+Shift+F")
        again = file_menu.Append(wx.ID_ANY, "&Repeat Last Message\tCtrl+Shift+R")
        file_menu.AppendSeparator()
        leave = file_menu.Append(wx.ID_EXIT, "E&xit\tAlt+F4")
        bar.Append(file_menu, "&File")
        sample = wx.Menu()
        self._menu_check = sample.AppendCheckItem(wx.ID_ANY, "&Wrap Long Lines\tCtrl+Shift+W")
        sample.AppendSeparator()
        sample.AppendRadioItem(wx.ID_ANY, "&Small Text\tCtrl+Shift+1")
        sample.AppendRadioItem(wx.ID_ANY, "&Medium Text\tCtrl+Shift+2")
        sample.AppendRadioItem(wx.ID_ANY, "&Large Text\tCtrl+Shift+3")
        more = wx.Menu()
        more.Append(wx.ID_ANY, "&First Item\tCtrl+Shift+7")
        more.Append(wx.ID_ANY, "S&econd Item\tCtrl+Shift+8")
        sample.AppendSubMenu(more, "M&ore")
        bar.Append(sample, "Sample Men&u")
        self.SetMenuBar(bar)
        self.Bind(wx.EVT_MENU, lambda _e: self._save_now(), save)
        self.Bind(wx.EVT_MENU, lambda _e: self._copy_report(), copy)
        self.Bind(wx.EVT_MENU, lambda _e: self._open_folder(), folder)
        self.Bind(wx.EVT_MENU, lambda _e: self._repeat_message(), again)
        self.Bind(wx.EVT_MENU, lambda _e: self.Close(), leave)

    def _repeat_message(self) -> None:
        """Show the last message again, spoken and on the display (braille.md N8)."""
        import bridges

        self.log.event("action", "Repeat Last Message: " + bridges.repeat_last())

    # -- page plumbing ----------------------------------------------------------

    def _new_page(self) -> tuple[wx.ScrolledWindow, wx.BoxSizer]:
        if self.context is not None:
            self.context.cancel_timers()
            self.context = None
        old = self.page
        page = wx.ScrolledWindow(self, style=wx.TAB_TRAVERSAL | wx.VSCROLL)
        page.SetScrollRate(0, self.FromDIP(16))
        sizer = wx.BoxSizer(wx.VERTICAL)
        page.SetSizer(sizer)
        self.page = page
        self._widgets = {}
        if old is not None:
            # The old page stays shown until the new one has focus: hiding the
            # window that holds focus sends focus to the frame, and a reader
            # speaks the window title before the new page.
            self._root.Detach(old)
            self._old_page = old
        self._root.Add(page, 1, wx.EXPAND)
        return page, sizer

    def _finish_page(self, focus: wx.Window | None) -> None:
        assert self.page is not None
        self.page.FitInside()
        self.Layout()
        if focus is not None:
            focus.SetFocus()
            if not self.IsShown():
                wx.CallAfter(focus.SetFocus)
        old, self._old_page = self._old_page, None
        if old is not None:
            old.Hide()
            wx.CallAfter(old.Destroy)

    def _reading(
        self, page: wx.Window, sizer: wx.Sizer, label: str, text: str, lines: int
    ) -> wx.TextCtrl:
        """Instructions go in the plain read-only edit box: the family default,
        and the control every reader has handled longest."""
        sizer.Add(wx.StaticText(page, label=label), 0, wx.TOP | wx.LEFT | wx.RIGHT, 8)
        box = wx.TextCtrl(page, value=text, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP)
        box.SetMinSize((-1, box.GetCharHeight() * lines + self.FromDIP(12)))
        sizer.Add(box, 0, wx.EXPAND | wx.ALL, 8)
        return box

    def _nav(self, page: wx.Window, sizer: wx.Sizer, *, back: bool, next_label: str) -> None:
        row = wx.BoxSizer(wx.HORIZONTAL)
        if back:
            previous = wx.Button(page, label="&Previous")
            previous.Bind(wx.EVT_BUTTON, lambda _e: self._go(-1))
            row.Add(previous, 0, wx.RIGHT, 8)
        forward = wx.Button(page, label=next_label)
        forward.Bind(wx.EVT_BUTTON, lambda _e: self._go(1))
        row.Add(forward, 0)
        sizer.Add(row, 0, wx.ALL, 8)

    # -- welcome and setup ------------------------------------------------------

    def _show_welcome(self) -> None:
        self.index = -2
        page, sizer = self._new_page()
        text = (
            f"{APP_NAME}, version {VERSION}.\n\n"
            "Thank you for helping. This tool finds out how your screen reader and your "
            "braille display handle each kind of control the QUILL apps use.\n\n"
            "How it works: each step shows one sample control and tells you which keys to "
            "press. Then you answer two questions, one about speech and one about braille, "
            "and add a note if something was odd. Press Next for the next step. You can "
            "leave any step unanswered, go back, or stop at any time; what you have "
            "answered is saved and the tool offers to continue next time.\n\n"
            "At the end you get one report. Copy it or save it, and send it to the person "
            "who gave you this tool.\n\n"
            "What the report contains: your answers and notes, your screen reader and its "
            "version, your Windows version, and technical facts about each sample control. "
            "It contains nothing else from your computer, and nothing is sent anywhere by "
            "this tool.\n\n"
            "The decision set is 15 steps and takes about 10 minutes. It is the one we "
            "need most.\n\n"
            "Three keys make it quick. F6 jumps from the sample to the questions, and "
            "Shift+F6 jumps back into the sample. When everything in a step was right, "
            "press Alt+G: it gives every question its correct answer and moves on. You "
            "only choose answers by hand for what went wrong.\n\n"
            "The tool also keeps a log of the keys you press inside each sample and where "
            "the cursor went, so we can compare what the computer did with what you felt. "
            "Nothing you type in the notes or on the setup page is logged.\n\n"
            "Press Next to begin."
        )
        box = self._reading(page, sizer, "&Welcome:", text, 18)
        self._nav(page, sizer, back=False, next_label="&Next")
        self.SetTitle(APP_NAME)
        self._finish_page(box)
        self._offer_resume()

    def _offer_resume(self) -> None:
        if self._resume_offered:
            return
        self._resume_offered = True
        if not self._state_path.is_file():
            return
        try:
            state = json.loads(self._state_path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return
        done = sum(1 for r in state.get("results", {}).values() if r.get("visits"))
        if not done:
            return

        def ask() -> None:
            answer = wx.MessageBox(
                f"You answered {done} step(s) last time. Continue where you left off?",
                APP_NAME,
                wx.YES_NO | wx.ICON_QUESTION,
                self,
            )
            if answer == wx.YES:
                self._resume(state)

        wx.CallAfter(ask)

    def _resume(self, state: dict[str, Any]) -> None:
        self.setup = dict(state.get("setup", {}))
        wanted = list(state.get("scenario_ids", []))
        by_id = {s.id: s for s in self.all_scenarios}
        self.scenarios = [by_id[i] for i in wanted if i in by_id]
        for key, raw in state.get("results", {}).items():
            result = Result()
            for name, value in raw.items():
                if hasattr(result, name):
                    setattr(result, name, value)
            self.results[key] = result
        target = min(int(state.get("index", 0)), len(self.scenarios))
        self.index = max(0, target)
        self._show_current()

    def _show_setup(self) -> None:
        self.index = -1
        page, sizer = self._new_page()
        intro = (
            "About your setup. Fill in what you know; every box is optional except the "
            "screen reader. Then choose how much to test and press Next.\n\n"
            "JAWS users: press JAWS Key+Q now, while this window has focus. JAWS says "
            "which settings and scripts are loaded for this tool. Type the name you hear "
            "in the JAWS settings name box.\n\n"
            "Screen scaling mode: leave it as it is for the first run. For a second run, "
            "choose Not DPI aware; the tool restarts itself in that mode and carries on. "
            "This finds out whether screen scaling is why braille goes blank."
        )
        first = self._reading(page, sizer, "&About this page:", intro, 7)
        grid = wx.FlexGridSizer(0, 2, 6, 8)
        grid.AddGrowableCol(1, 1)
        detected = [name for name in self.env.get("readers_running", {}) if name in READERS]
        default_reader = detected[0] if detected else "None"

        def text_row(key: str, label: str, value: str = "") -> None:
            grid.Add(wx.StaticText(page, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            ctrl = wx.TextCtrl(page, value=self.setup.get(key, value))
            grid.Add(ctrl, 1, wx.EXPAND)
            self._widgets[key] = ctrl

        def choice_row(key: str, label: str, options: list[str], value: str) -> None:
            grid.Add(wx.StaticText(page, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            ctrl = wx.Choice(page, choices=options)
            chosen = self.setup.get(key, value)
            ctrl.SetSelection(options.index(chosen) if chosen in options else 0)
            grid.Add(ctrl, 1, wx.EXPAND)
            self._widgets[key] = ctrl

        choice_row("Screen reader", "&Screen reader:", READERS, default_reader)
        version = ""
        described = self.env.get("readers_running", {}).get(default_reader, "")
        if "(" in described:
            version = described.rsplit("(", 1)[1].rstrip(")")
        text_row("Screen reader version", "Screen reader &version:", version)
        text_row("Braille display", "Braille &display make and model:")
        text_row("Display cells", "Number of &cells:")
        choice_row(
            "Display connection",
            "C&onnection:",
            ["Not answered", "USB", "Bluetooth", "Built in", "No display"],
            "Not answered",
        )
        choice_row(
            "Braille output",
            "&Braille output:",
            ["Not answered", "Computer braille", "Uncontracted", "Contracted", "No display"],
            "Not answered",
        )
        choice_row(
            "Braille mode",
            "Braille &mode (JAWS: Structured or Line; NVDA: tether):",
            [
                "Not answered",
                "JAWS Structured",
                "JAWS Line",
                "JAWS Speech History",
                "NVDA tethered to focus",
                "NVDA tethered to review",
                "NVDA automatic",
                "Other",
            ],
            "Not answered",
        )
        text_row("Flash messages", "F&lash message time setting, if you know it:")
        text_row("JAWS settings name", "JAWS only: settings name spoken by JAWS Key+&Q:")
        choice_row(
            "Screen scaling mode",
            "Screen scalin&g mode for this run:",
            list(DPI_MODES.values()),
            DPI_MODES[_dpi_mode],
        )
        text_row("Name or contact", "Your name or &e-mail (optional):")
        groups = sorted({s.group for s in self.all_scenarios}, key=_group_order(self.all_scenarios))
        choice_row(
            "Test set",
            "&How much to test:",
            [
                DECISION,
                CONCERNS,
                "Quick set (about 15 minutes)",
                "Full set: every step (several hours)",
                CHECK,
                RETEST,
            ]
            + [f"Only: {group}" for group in groups],
            DECISION,
        )
        import jaws_setting

        self._jaws_note = None
        if jaws_setting.app_name() is not None and jaws_setting.folders():
            choice_row(
                "JAWS braille setting",
                "&JAWS braille setting (now " + jaws_setting.state().split(" (")[0] + "):",
                jaws_setting.CHOICES,
                jaws_setting.LEAVE,
            )
            self._jaws_note = wx.StaticText(
                page,
                label=(
                    "JAWS only, and for diagnosis only: leave JAWS as it is unless you were "
                    "asked to change this. The decision set is run with no setting. If you "
                    "installed one before, choose Remove."
                ),
            )
            self._jaws_note.Wrap(self.FromDIP(900))
        sizer.Add(grid, 0, wx.EXPAND | wx.ALL, 8)
        if self._jaws_note is not None:
            sizer.Add(self._jaws_note, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 8)
        self._nav(page, sizer, back=True, next_label="&Next")
        self.SetTitle(f"Your setup - {APP_NAME}")
        self._finish_page(first)

    def _read_setup(self) -> None:
        for key, ctrl in self._widgets.items():
            self.setup[key] = (
                ctrl.GetStringSelection()
                if isinstance(ctrl, wx.Choice)
                else ctrl.GetValue().strip()
            )
        import jaws_setting

        wanted = self.setup.pop("JAWS braille setting", jaws_setting.LEAVE)
        changed, outcome = jaws_setting.apply(wanted)
        self.env["jaws_braille_setting"] = outcome
        self.setup["JAWS braille setting"] = outcome.split(" (")[0]
        if changed:
            wx.MessageBox(
                "The JAWS braille setting is now " + outcome.split(" (")[0] + ". "
                "JAWS reads it when this tool starts. Please close this tool now and open "
                "it again; it will offer to continue where you are.",
                APP_NAME,
                wx.OK | wx.ICON_INFORMATION,
                self,
            )
        with contextlib.suppress(Exception):
            kept = {key: self.setup.get(key, "") for key in _REMEMBERED}
            self._remember_path.write_text(json.dumps(kept), encoding="utf-8")
        reader = self.setup.get("Screen reader", "None")
        chosen = self.setup.get("Test set", "")
        picked = []
        for scenario in self.all_scenarios:
            if scenario.readers and reader not in scenario.readers:
                continue
            if chosen.startswith("Quick") and not scenario.core:
                continue
            if chosen == DECISION and scenario.id not in DECISION_IDS:
                continue
            if chosen == CONCERNS and not (
                scenario.id[0] in CONCERN_PREFIXES or scenario.id in CONCERN_EXTRA_IDS
            ):
                continue
            if chosen == RETEST and scenario.id not in RETEST_IDS:
                continue
            if chosen == CHECK and scenario.id not in CHECK_IDS:
                continue
            if chosen.startswith("Only: ") and scenario.group != chosen[6:]:
                continue
            picked.append(scenario)
        if chosen == DECISION:
            # In the order that finds the cause soonest, not the order written.
            picked.sort(key=lambda scenario: DECISION_IDS.index(scenario.id))
        self.scenarios = picked
        self.log.facts("setup", {k: v for k, v in self.setup.items() if k != "Name or contact"})
        self.log.event("setup", f"{len(picked)} steps: " + " ".join(s.id for s in picked))

    # -- a step -----------------------------------------------------------------

    def _show_step(self) -> None:
        scenario = self.scenarios[self.index]
        result = self.results.setdefault(scenario.id, Result())
        result.visits += 1
        page, sizer = self._new_page()
        self.log.begin_step(scenario.id, scenario.title)
        total = len(self.scenarios)
        heading = (
            f"Step {self.index + 1} of {total}. {scenario.title}. ({scenario.id}, {scenario.group})"
        )
        body = f"{heading}\n\n{scenario.steps}"
        if scenario.expect:
            body += f"\n\nWhat correct looks like: {scenario.expect}"
        instructions = self._reading(page, sizer, "&Instructions:", body, 9)
        # Samples are children of the page, never of a group box: version 1.0.0
        # put every sample inside a wx.StaticBox, and a reader then showed the
        # box and the label with the braille cursor parked on them. A group box
        # is now something a step asks for (BuildContext.group_box), so its
        # effect is measured instead of applied to everything.
        box = wx.BoxSizer(wx.VERTICAL)
        holder = page
        context = BuildContext(self, holder, box)
        self.context = context
        result.build_error = ""
        try:
            scenario.build(context)
        except Exception as exc:  # noqa: BLE001 - one broken sample must not end the run
            result.build_error = f"{type(exc).__name__}: {exc}"
            self.log.error(f"{scenario.id} could not be built", exc)
            box.Add(
                wx.StaticText(
                    holder, label=f"This sample could not be built: {result.build_error}"
                ),
                0,
                wx.ALL,
                8,
            )
            instructions.SetValue(
                f"{heading}\n\nThis sample could not be built on your computer, so there "
                "is nothing to test in this step. Press Alt+N for the next step. The "
                f"report records the reason: {result.build_error}"
            )
        if context.focus_target is not None:
            result.native = native_info(context.focus_target)
            result.native.update(context.facts)
            chain: list[str] = []
            ancestor = context.focus_target.GetParent()
            while ancestor is not None and not ancestor.IsTopLevel():
                chain.append(type(ancestor).__name__)
                ancestor = ancestor.GetParent()
            result.native["parents"] = "/".join(chain) or "none"
            handle = getattr(context.surface, "hwnd", 0) or context.focus_target.GetHandle()
            result.accessible = probelog.accessible_facts(int(handle))
            self.log.facts("control", result.native)
            self.log.facts("accessibility", result.accessible)
        sizer.Add(box, 1, wx.EXPAND | wx.ALL, 8)

        grid = wx.FlexGridSizer(0, 2, 6, 8)
        grid.AddGrowableCol(1, 1)

        def question(key: str, label: str, options: list[str], value: str) -> None:
            grid.Add(wx.StaticText(page, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
            ctrl = wx.Choice(page, choices=options)
            ctrl.SetSelection(options.index(value) if value in options else 0)
            grid.Add(ctrl, 1, wx.EXPAND)
            self._widgets[key] = ctrl

        question("speech", "&Speech:", SPEECH_CHOICES, result.speech)
        question("braille", "&Braille:", BRAILLE_CHOICES, result.braille)
        if scenario.after_message:
            question("after", "&After the message:", AFTER_MESSAGE_CHOICES, result.after)
        for number, key in enumerate(scenario.checks, start=1):
            check = CHECKS[key]
            question(
                f"check:{key}",
                f"&{number}. {check.label}:",
                check.options,
                result.checks.get(key, NOT_ANSWERED),
            )
        grid.Add(
            wx.StaticText(page, label="N&otes (what you heard or felt instead):"),
            0,
            wx.ALIGN_CENTER_VERTICAL,
        )
        notes = wx.TextCtrl(page, value=result.notes)
        grid.Add(notes, 1, wx.EXPAND)
        self._widgets["notes"] = notes
        sizer.Add(grid, 0, wx.EXPAND | wx.ALL, 8)
        last = self.index == total - 1
        good = wx.Button(page, label="Everything was ri&ght: answer and go on")
        good.Bind(wx.EVT_BUTTON, lambda _e: self._all_right())
        sizer.Add(good, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._nav(page, sizer, back=True, next_label="&Next: finish" if last else "&Next")
        self.SetTitle(f"Step {self.index + 1} of {total}: {scenario.title} - {APP_NAME}")
        self.SetStatusText(f"Step {self.index + 1} of {total}", 0)
        self.SetStatusText(scenario.group, 1)
        self._entered = time.monotonic()
        self._finish_page(instructions)

    def _all_right(self) -> None:
        """Give every question on this step its right answer and move on.

        Most steps are right in most setups, and choosing "correct" from three
        or more lists every time is where the minutes go. A question already
        answered by hand keeps its answer. A tester with no display has the
        braille questions set to say so, not to "correct".
        """
        widgets = self._widgets
        if "speech" not in widgets:
            return
        no_display = self.setup.get("Display connection") == "No display"

        def choose(key: str, value: str) -> None:
            ctrl = widgets.get(key)
            if ctrl is None or ctrl.GetStringSelection() != NOT_ANSWERED:
                return
            if no_display and "I have no braille display" in ctrl.GetStrings():
                value = "I have no braille display"
            ctrl.SetStringSelection(value)

        choose("speech", next(iter(GOOD_SPEECH)))
        choose("braille", next(iter(GOOD_BRAILLE)))
        choose("after", next(iter(GOOD_AFTER)))
        for key, ctrl in widgets.items():
            if key.startswith("check:"):
                check = CHECKS[key[6:]]
                if not check.record_only and ctrl.GetStringSelection() == NOT_ANSWERED:
                    choose(key, sorted(check.good)[0])
        self.log.event("answer", "Everything was right (Alt+G)")
        self._go(1)

    def _leave_step(self) -> None:
        if not 0 <= self.index < len(self.scenarios):
            return
        scenario = self.scenarios[self.index]
        result = self.results.setdefault(scenario.id, Result())
        widgets = self._widgets
        if "speech" in widgets:
            result.speech = widgets["speech"].GetStringSelection()
            result.braille = widgets["braille"].GetStringSelection()
            if "after" in widgets:
                result.after = widgets["after"].GetStringSelection()
            result.notes = widgets["notes"].GetValue()
            for key, ctrl in widgets.items():
                if key.startswith("check:"):
                    result.checks[key[6:]] = ctrl.GetStringSelection()
            self.log.event("answer", f"speech: {result.speech}")
            self.log.event("answer", f"braille: {result.braille}")
            if "after" in widgets:
                self.log.event("answer", f"after the message: {result.after}")
            for key, value in result.checks.items():
                self.log.event("answer", f"{key}: {value}")
            if result.notes.strip():
                self.log.event("answer", f"notes: {result.notes.strip()}")
        result.seconds += max(0.0, time.monotonic() - self._entered)
        if self.log.step_id == scenario.id:
            result.timeline = (result.timeline + self.log.end_step())[-probelog.SessionLog.STEP_LINES:]
        if self.context is not None:
            fresh = dict(self.context.observed.__dict__)
            earlier = result.observed or {}
            for key in ("focus_count", "keys", "nav_keys", "caret_moves", "selection_changes"):
                fresh[key] = int(fresh.get(key, 0)) + int(earlier.get(key, 0))
            fresh["actions"] = list(earlier.get("actions", [])) + list(fresh.get("actions", []))
            result.observed = fresh
        self._save_state()

    # -- finish -----------------------------------------------------------------

    def _show_finish(self) -> None:
        page, sizer = self._new_page()
        path = self._save_report(announce=False)
        report = self._report_text()
        problems = sum(
            1 for s in self.scenarios if s.id in self.results and is_problem(s, self.results[s.id])
        )
        answered = sum(1 for s in self.scenarios if _answered(self.results.get(s.id)))
        summary = (
            f"Finished. You answered {answered} of {len(self.scenarios)} steps and reported "
            f"{problems} problem(s).\n\n"
            + (
                f"The report is saved here:\n{path}\n\n"
                if path is not None
                else "The report could not be saved to a file. Use Copy Report.\n\n"
            )
            + "Please send it to the person who gave you this tool. Copy Report puts the "
            "whole report on the clipboard, ready to paste into an e-mail. The report is "
            "also shown below. It ends with a Decisions section worked out from your "
            "answers.\n\n"
            + (
                f"A full log of this session is saved beside it:\n{self.log.path}\n"
                "If you can, attach that file too."
                if self.log.path is not None
                else ""
            )
        )
        first = self._reading(page, sizer, "Fi&nished:", summary, 12)
        self.log.event("finish", f"answered {answered} of {len(self.scenarios)}, {problems} problems")
        row = wx.BoxSizer(wx.HORIZONTAL)
        for label, handler in (
            ("&Copy Report", self._copy_report),
            ("&Save Report As...", self._save_report_as),
            ("&Open Reports Folder", self._open_folder),
        ):
            button = wx.Button(page, label=label)
            button.Bind(wx.EVT_BUTTON, lambda _e, h=handler: h())
            row.Add(button, 0, wx.RIGHT, 8)
        sizer.Add(row, 0, wx.ALL, 8)
        sizer.Add(wx.StaticText(page, label="&Report:"), 0, wx.TOP | wx.LEFT | wx.RIGHT, 8)
        view = wx.TextCtrl(
            page, value=report, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP | wx.HSCROLL
        )
        view.SetMinSize((-1, view.GetCharHeight() * 12))
        sizer.Add(view, 1, wx.EXPAND | wx.ALL, 8)
        row2 = wx.BoxSizer(wx.HORIZONTAL)
        previous = wx.Button(page, label="&Previous")
        previous.Bind(wx.EVT_BUTTON, lambda _e: self._go(-1))
        row2.Add(previous, 0, wx.RIGHT, 8)
        close = wx.Button(page, label="C&lose")
        close.Bind(wx.EVT_BUTTON, lambda _e: self.Close())
        row2.Add(close, 0)
        sizer.Add(row2, 0, wx.ALL, 8)
        self.SetTitle(f"Finished - {APP_NAME}")
        self.SetStatusText("Finished", 0)
        self.SetStatusText("", 1)
        with contextlib.suppress(OSError):
            self._state_path.unlink()
        self._finish_page(first)

    # -- moving -----------------------------------------------------------------

    def _go(self, step: int) -> None:
        if self.index == -1:
            self._read_setup()
            if step > 0 and not self.scenarios:
                wx.MessageBox(
                    "That choice has no steps for your screen reader.", APP_NAME, wx.OK, self
                )
                return
            wanted = next(
                (k for k, v in DPI_MODES.items() if v == self.setup.get("Screen scaling mode")),
                _dpi_mode,
            )
            if step > 0 and wanted != _dpi_mode and self._restart_in(wanted):
                return
        self._leave_step()
        self.index += step
        self._show_current()

    def _restart_in(self, mode: str) -> bool:
        """Start the tool again in another DPI mode and carry on at step 1.

        DPI awareness is fixed when a program starts, so changing it means a
        new process. The answers so far are saved first; the new process picks
        them up without asking.
        """
        self.index = 0
        self._save_state()
        command = [sys.executable]
        if not getattr(sys, "frozen", False):
            command.append(str(Path(__file__).resolve()))
        command += ["--dpi", mode, "--resume"]
        try:
            import subprocess

            subprocess.Popen(command, close_fds=True)  # noqa: S603 - this program itself
        except OSError as exc:
            self.log.error("could not restart in another DPI mode", exc)
            wx.MessageBox(
                f"The tool could not restart itself: {exc}. Carrying on in the present mode.",
                APP_NAME,
                wx.OK | wx.ICON_ERROR,
                self,
            )
            self.index = -1
            return False
        self.log.event("setup", f"restarting in DPI mode {mode}")
        self._restarting = True
        self.Close()
        return True

    def _show_current(self) -> None:
        if self.index < 0:
            self.SetStatusText("Ready", 0)
            self.SetStatusText("", 1)
        if self.index <= -2:
            self._show_welcome()
        elif self.index == -1:
            self._show_setup()
        elif self.index >= len(self.scenarios):
            self.index = len(self.scenarios)
            self._show_finish()
        else:
            self._show_step()

    # -- saving -----------------------------------------------------------------

    def _report_text(self) -> str:
        return build_report(self.setup, self.env, self.scenarios, self.results)

    def _save_state(self) -> None:
        state = {
            "setup": self.setup,
            "index": self.index,
            "scenario_ids": [s.id for s in self.scenarios],
            "results": {key: value.__dict__ for key, value in self.results.items()},
        }
        with contextlib.suppress(OSError):
            self._state_path.write_text(json.dumps(state, default=str), encoding="utf-8")

    def _save_now(self) -> None:
        self._leave_and_stay()
        self._save_report(announce=True)

    def _save_report(self, *, announce: bool, quiet: bool = False) -> Path | None:
        if self._report_path is None:
            self._report_path = (
                reports_dir() / f"braille-probe-report-{datetime.now():%Y%m%d-%H%M%S}.txt"
            )
        try:
            self._report_path.write_text(self._report_text(), encoding="utf-8-sig", newline="")
        except OSError as exc:
            if not quiet:
                wx.MessageBox(
                    f"The report could not be saved: {exc}", APP_NAME, wx.OK | wx.ICON_ERROR, self
                )
            return None
        if announce:
            wx.MessageBox(f"Report saved:\n{self._report_path}", APP_NAME, wx.OK, self)
        return self._report_path

    def _save_report_as(self) -> None:
        with wx.FileDialog(
            self,
            "Save the report",
            defaultDir=str(reports_dir()),
            defaultFile="braille-probe-report.txt",
            wildcard="Text files (*.txt)|*.txt",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        try:
            target.write_text(self._report_text(), encoding="utf-8-sig", newline="")
        except OSError as exc:
            wx.MessageBox(
                f"The report could not be saved: {exc}", APP_NAME, wx.OK | wx.ICON_ERROR, self
            )
            return
        wx.MessageBox(f"Report saved:\n{target}", APP_NAME, wx.OK, self)

    def _copy_report(self) -> None:
        self._leave_and_stay()
        if wx.TheClipboard.Open():
            try:
                wx.TheClipboard.SetData(wx.TextDataObject(self._report_text()))
                wx.TheClipboard.Flush()
            finally:
                wx.TheClipboard.Close()
            wx.MessageBox("The report is on the clipboard.", APP_NAME, wx.OK, self)
        else:
            wx.MessageBox(
                "The clipboard is busy. Try again.", APP_NAME, wx.OK | wx.ICON_ERROR, self
            )

    def _leave_and_stay(self) -> None:
        """Take the current step's answers without leaving it (for save and copy)."""
        if 0 <= self.index < len(self.scenarios):
            entered = self._entered
            self._leave_step()
            self._entered = time.monotonic() if entered else 0.0
            if self.context is not None:
                # Reset in place: the watchers hold this object, and a new one
                # would leave them counting into the old.
                self.context.observed.__dict__.update(Observed().__dict__)

    def _open_folder(self) -> None:
        with contextlib.suppress(Exception):
            os.startfile(str(reports_dir()))  # noqa: S606 - the user's own Documents folder

    def _on_close(self, event: wx.CloseEvent) -> None:
        # Never a modal from inside EVT_CLOSE on Windows: save quietly and go.
        with contextlib.suppress(Exception):
            if 0 <= self.index < len(self.scenarios) and not getattr(self, "_restarting", False):
                self._leave_step()
                self._save_report(announce=False, quiet=True)
        if self.context is not None:
            self.context.cancel_timers()
        self.log.close()
        event.Skip()


def _group_order(scenarios: list[Scenario]) -> Callable[[str], int]:
    order: dict[str, int] = {}
    for scenario in scenarios:
        order.setdefault(scenario.group, len(order))
    return lambda group: order.get(group, 999)


# ---------------------------------------------------------------------- main


def set_dpi_mode(mode: str) -> None:
    """Declare this process's DPI awareness. Must run before any window exists."""
    global _dpi_mode
    _dpi_mode = mode if mode in _DPI_CONTEXT else "permonitor"
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(_DPI_CONTEXT[_dpi_mode]))
    except Exception:  # noqa: BLE001
        with contextlib.suppress(Exception):
            ctypes.windll.shcore.SetProcessDpiAwareness(
                {"unaware": 0, "system": 1, "permonitor": 2}[_dpi_mode]
            )


def dpi_facts() -> dict[str, Any]:
    """What Windows says this process's DPI awareness really is, and the true scale.

    The mode asked for is not proof: a manifest can fix awareness before any
    code runs. This reads it back, and reads the real scale factor through a
    per-monitor-aware thread context, because an unaware process is otherwise
    told 100 percent whatever the screen is set to.
    """
    facts: dict[str, Any] = {}
    if sys.platform != "win32":
        return facts
    try:
        user32 = ctypes.windll.user32
        user32.GetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        user32.GetAwarenessFromDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        actual = user32.GetAwarenessFromDpiAwarenessContext(user32.GetThreadDpiAwarenessContext())
        facts["dpi_awareness_actual"] = {0: "unaware", 1: "system", 2: "per-monitor"}.get(
            actual, str(actual)
        )
        user32.SetThreadDpiAwarenessContext.restype = ctypes.c_void_p
        user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
        before = user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
        try:
            facts["windows_scale_percent"] = round(user32.GetDpiForSystem() * 100 / 96)
        finally:
            if before:
                user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(before))
    except Exception as exc:  # noqa: BLE001
        facts["dpi_error"] = str(exc)
    return facts


def load_scenarios() -> list[Scenario]:
    from scenarios_standard import standard_scenarios

    found = list(standard_scenarios())
    try:
        from scenarios_v15 import v15_scenarios

        found.extend(v15_scenarios())
    except Exception as exc:  # noqa: BLE001 - the earlier steps still run
        found.append(_import_failure(exc, "B00", "The version 1.5 steps"))
    try:
        from quill_cases import quill_scenarios

        found.extend(quill_scenarios())
    except Exception as exc:  # noqa: BLE001 - the standard set still runs
        found.append(_import_failure(exc, "Q00", "QUILL's own controls"))
    seen: set[str] = set()
    for scenario in found:
        if scenario.id in seen:
            raise ValueError(f"duplicate scenario id {scenario.id}")
        seen.add(scenario.id)
    # Earlier steps gain the fixed questions the Decisions block needs. Their
    # IDs, controls and key presses are unchanged, so old reports still compare.
    with contextlib.suppress(ImportError):
        from scenarios_v15 import EXTRA_CHECKS, EXTRA_STEPS

        for scenario in found:
            if scenario.id in EXTRA_CHECKS:
                scenario.checks = EXTRA_CHECKS[scenario.id]
                scenario.steps += EXTRA_STEPS.get(scenario.id, "")
    for scenario in found:
        for key in scenario.checks:
            if key not in CHECKS:
                raise ValueError(f"{scenario.id} asks an unknown question {key}")
    return found


def _import_failure(exc: Exception, id_: str, what: str) -> Scenario:
    def build(_context: BuildContext) -> None:
        raise RuntimeError(f"{what} could not be loaded: {exc!r}")

    return Scenario(
        id=id_,
        group=what,
        title=f"{what} are missing from this build",
        what="import failure",
        steps="Nothing to test here. Press Next. The report records why.",
        build=build,
        core=True,
    )


def selftest(target: str) -> int:
    """Build every scenario once, with no person present, and write a report."""
    app = wx.App()
    scenarios = load_scenarios()
    # Its own state file, its own log and no resume prompt: a self-test must
    # never touch, or stop to ask about, a real session on this machine.
    log_path = Path(target).with_suffix(".log.txt")
    with contextlib.suppress(OSError):
        log_path.unlink()
    log = probelog.SessionLog(log_path.parent, name=log_path.name)
    frame = ProbeFrame(
        scenarios,
        state_path=Path(target).with_suffix(".state.json"),
        offer_resume=False,
        log=log,
    )
    frame.setup = {"Screen reader": "selftest", "Test set": "Full set"}
    frame.scenarios = scenarios
    failures = 0
    for index, scenario in enumerate(scenarios):
        frame.index = index
        frame._show_step()
        wx.SafeYield()
        if frame.results[scenario.id].build_error:
            failures += 1
        frame._leave_step()
    # The message senders are only imported when a tester presses a button, so
    # a build that left one of them out would pass every step above.
    import bridges

    lines = ["", "Message senders:"]
    for name, make in (
        ("QUILL announcement engine", bridges._quill),
        ("QUILL announcement service", bridges._service),
        ("QUILL Lite voice", bridges._lite),
    ):
        try:
            make()
            lines.append(f"  {name}: loaded")
        except Exception as exc:  # noqa: BLE001 - the answer goes in the report
            failures += 1
            lines.append(f"  {name}: FAILED {type(exc).__name__}: {exc}")
    for name, state in bridges.describe().items():
        lines.append(f"  {name}: {state}")
    lines.append(f"Errors in the session log: {log.errors}")
    lines.append(f"Self-test result: {'FAILED' if failures else 'passed'}, {failures} failure(s)")
    text = frame._report_text() + chr(10).join(lines) + chr(10)
    Path(target).write_text(text, encoding="utf-8-sig", newline="")
    with contextlib.suppress(OSError):
        frame._state_path.unlink()
    frame.Destroy()
    app.Yield()
    log.close()
    return 1 if failures else 0


def _option(name: str) -> str:
    """The value after a command-line option, or an empty string."""
    if name in sys.argv:
        index = sys.argv.index(name)
        if index + 1 < len(sys.argv):
            return sys.argv[index + 1]
    return ""


def main() -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.modules.setdefault("braille_probe", sys.modules[__name__])
    # Before any window: --dpi unaware | system | permonitor (the default).
    set_dpi_mode(_option("--dpi") or "permonitor")
    target = _option("--selftest")
    if target:
        return selftest(target)
    log = probelog.SessionLog(reports_dir())

    def crashed(kind: type[BaseException], exc: BaseException, trace: Any) -> None:
        exc.__traceback__ = trace
        log.error(f"unhandled {kind.__name__}", exc)

    sys.excepthook = crashed
    app = wx.App()
    resume = "--resume" in sys.argv
    frame = ProbeFrame(load_scenarios(), offer_resume=not resume, log=log)
    if resume:
        with contextlib.suppress(Exception):
            frame._resume(json.loads(frame._state_path.read_text(encoding="utf-8")))
    frame.Show()
    app.MainLoop()
    log.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
