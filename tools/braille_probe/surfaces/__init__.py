"""Candidate editor and reading surfaces, each behind one small interface.

Rule 7 of braille.md: every candidate surface is built and proven here, in
the probe, before anything under ``quill/`` changes. Each surface answers the
same few calls, so the winner can be lifted into QUILL behind the editor
interface unchanged.

The four kinds:

``rich50``   wx's own TextCtrl with TE_RICH2: window class RICHEDIT50W.
``rich20``   the older RichEdit 2.0 (RichEdit20W), a raw child window.
``wxplain``  wx's plain multi-line TextCtrl: window class EDIT.
``rawedit``  a raw Win32 EDIT child window with its own offset layer and undo.
"""

from __future__ import annotations

import contextlib
import ctypes
from collections.abc import Callable
from typing import Any

import wx

from . import richfmt
from .offsets import LineMap, normalise, to_native
from .undo import UndoStack

KINDS = ("rich50", "rich20", "wxplain", "rawedit")

TITLES = {
    "rich50": "today's rich edit box (RICHEDIT50W)",
    "rich20": "the older rich edit box (RichEdit 2.0)",
    "wxplain": "the toolkit's plain edit box",
    "rawedit": "a raw Windows edit box",
}

_KEEP_ALIVE: list[Any] = []  # window-procedure callbacks must outlive their windows

_WS_CHILD, _WS_VISIBLE, _WS_TABSTOP = 0x40000000, 0x10000000, 0x00010000
_WS_VSCROLL, _WS_HSCROLL = 0x00200000, 0x00100000
_ES_MULTILINE, _ES_AUTOVSCROLL, _ES_AUTOHSCROLL = 0x0004, 0x0040, 0x0080
_ES_NOHIDESEL, _ES_READONLY, _ES_WANTRETURN = 0x0100, 0x0800, 0x1000
_WS_EX_CLIENTEDGE = 0x0200
_EM_GETSEL, _EM_SETSEL, _EM_SCROLLCARET = 0x00B0, 0x00B1, 0x00B7
_EM_GETMODIFY, _EM_SETMODIFY, _EM_SETLIMITTEXT = 0x00B8, 0x00B9, 0x00C5
_EM_UNDO, _EM_CANUNDO, _EM_REDO = 0x00C7, 0x00C6, 0x0454
_WM_SETFONT, _WM_KEYDOWN, _WM_CHAR, _WM_SETFOCUS = 0x0030, 0x0100, 0x0102, 0x0007
_WM_KEYUP, _WM_NCDESTROY, _WM_LBUTTONUP = 0x0101, 0x0082, 0x0202
_VK_TAB, _VK_F6, _VK_Z, _VK_Y = 0x09, 0x75, 0x5A, 0x59

KeyHandler = Callable[[int, bool, bool, bool], bool]


def window_class(hwnd: int) -> str:
    buffer = ctypes.create_unicode_buffer(256)
    ctypes.windll.user32.GetClassNameW(ctypes.c_void_p(hwnd), buffer, 256)
    return buffer.value


class Surface:
    """What every candidate answers. ``window`` is what goes in the sizer."""

    kind = ""
    window: wx.Window
    hwnd: int = 0

    def set_text(self, text: str) -> None:
        raise NotImplementedError

    def get_text(self) -> str:
        raise NotImplementedError

    def get_selection(self) -> tuple[int, int]:
        raise NotImplementedError

    def set_selection(self, start: int, end: int) -> None:
        raise NotImplementedError

    _map: LineMap | None = None
    _map_for: str | None = None

    def _lines(self) -> LineMap:
        """The line map of the current text, rebuilt only when the text changed."""
        text = self.get_text()
        if self._map is None or self._map_for is not text:
            self._map = LineMap(text)
            self._map_for = text
        return self._map

    def line_column(self) -> tuple[int, int]:
        """Zero-based line and column of the caret, by line break, not by wrap."""
        return self._lines().line_column(self.get_selection()[1])

    def line_text(self, line: int) -> str:
        lines = self._lines()
        if not 0 <= line < lines.line_count:
            return ""
        start = lines.line_start(line)
        end = lines.line_start(line + 1) - 1 if line + 1 < lines.line_count else lines.length
        return self.get_text()[start:end]

    def undo(self) -> bool:
        raise NotImplementedError

    def redo(self) -> bool:
        raise NotImplementedError

    def set_read_only(self, read_only: bool) -> None:
        raise NotImplementedError

    def class_name(self) -> str:
        return window_class(self.hwnd)

    def focus(self) -> None:
        self.window.SetFocus()


class WxSurface(Surface):
    """A wx.TextCtrl: ``rich50`` with TE_RICH2, ``wxplain`` without."""

    def __init__(
        self,
        parent: wx.Window,
        kind: str,
        *,
        read_only: bool = False,
        wrap: bool = True,
        border: bool = True,
        process_tab: bool = False,
        control: wx.TextCtrl | None = None,
    ) -> None:
        self.kind = kind
        if control is None:
            style = wx.TE_MULTILINE | (wx.TE_WORDWRAP if wrap else wx.TE_DONTWRAP | wx.HSCROLL)
            if kind == "rich50":
                style |= wx.TE_RICH2
            if read_only:
                style |= wx.TE_READONLY
            if not border:
                style |= wx.BORDER_NONE
            if process_tab:
                style |= wx.TE_PROCESS_TAB
            # Text is always set after creation: more than 64 KB passed at
            # construction makes wx build a RichEdit box without saying so.
            control = wx.TextCtrl(parent, style=style)
        self.window = self.box = control
        self.hwnd = int(control.GetHandle())

    def set_text(self, text: str) -> None:
        self.box.SetValue(normalise(text))
        self.box.SetInsertionPoint(0)
        self.box.EmptyUndoBuffer()

    def get_text(self) -> str:
        return normalise(self.box.GetValue())

    def get_selection(self) -> tuple[int, int]:
        start, end = self.box.GetSelection()
        if self.kind == "wxplain":
            # wx counts a line break as two positions in a plain EDIT box.
            text = self.get_text()
            lines = LineMap(text)
            return lines.to_text(start), lines.to_text(end)
        return int(start), int(end)

    def set_selection(self, start: int, end: int) -> None:
        if self.kind == "wxplain":
            lines = LineMap(self.get_text())
            start, end = lines.to_native(start), lines.to_native(end)
        self.box.SetSelection(start, end)
        self.box.ShowPosition(end)

    def line_column(self) -> tuple[int, int]:
        answer = self.box.PositionToXY(self.box.GetInsertionPoint())
        return int(answer[-1]), int(answer[-2])

    def line_text(self, line: int) -> str:
        return self.box.GetLineText(line) if 0 <= line < self.box.GetNumberOfLines() else ""

    def undo(self) -> bool:
        if not self.box.CanUndo():
            return False
        self.box.Undo()
        return True

    def redo(self) -> bool:
        if not self.box.CanRedo():
            return False
        self.box.Redo()
        return True

    def set_read_only(self, read_only: bool) -> None:
        self.box.SetEditable(not read_only)


class NativeSurface(Surface):
    """A raw child window (EDIT or RichEdit20W) hosted in a wx panel.

    wx will not create either of these for us: its plain box is an EDIT with
    wx's own handling on top, and its rich box is always RICHEDIT50W. The
    panel passes focus to the child. Tab, Shift+Tab and F6 are caught before
    the child sees them so a tester can always leave, and any key the step
    registered is offered to the step first.
    """

    def __init__(
        self,
        parent: wx.Window,
        kind: str,
        *,
        read_only: bool = False,
        wrap: bool = True,
        border: bool = True,
        process_tab: bool = False,
        on_key: KeyHandler | None = None,
        on_event: Callable[[str, int], None] | None = None,
        name: str = "Document",
    ) -> None:
        self.kind = kind
        self._rich = kind == "rich20"
        self._process_tab = process_tab
        self._on_key = on_key
        self._on_event = on_event
        self._stack = UndoStack()
        self._cache: str | None = None
        self._replaying = False
        user32 = ctypes.windll.user32
        if self._rich:
            ctypes.windll.kernel32.LoadLibraryW("riched20.dll")
        host = wx.Panel(parent, style=wx.TAB_TRAVERSAL)
        host.SetName(name)
        self.window = self.host = host
        style = _WS_CHILD | _WS_VISIBLE | _WS_TABSTOP | _WS_VSCROLL
        style |= _ES_MULTILINE | _ES_AUTOVSCROLL | _ES_NOHIDESEL
        if not wrap:
            style |= _WS_HSCROLL | _ES_AUTOHSCROLL
        style |= _ES_READONLY if read_only else _ES_WANTRETURN
        user32.CreateWindowExW.restype = ctypes.c_void_p
        user32.CreateWindowExW.argtypes = (
            [ctypes.c_uint32, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint32]
            + [ctypes.c_int] * 4
            + [ctypes.c_void_p] * 4
        )
        hwnd = user32.CreateWindowExW(
            _WS_EX_CLIENTEDGE if border else 0,
            "RichEdit20W" if self._rich else "EDIT",
            "",
            style,
            0, 0, 400, 200,
            ctypes.c_void_p(host.GetHandle()), None, None, None,
        )  # fmt: skip
        if not hwnd:
            raise OSError(f"{'RichEdit20W' if self._rich else 'EDIT'} could not be created")
        self.hwnd = int(hwnd)
        self._send = richfmt._send
        with contextlib.suppress(Exception):
            self._send(self.hwnd, _WM_SETFONT, int(host.GetFont().GetHFONT()), 1)
        # An EDIT box stops a person typing at 30,000 characters unless told
        # otherwise; a RichEdit box stops at 64 KB.
        if self._rich:
            self._send(self.hwnd, richfmt.EM_EXLIMITTEXT, 0, 0x7FFFFFFE)
        else:
            self._send(self.hwnd, _EM_SETLIMITTEXT, 0x7FFFFFFE, 0)

        def fit(event: wx.Event) -> None:
            width, height = host.GetClientSize()
            user32.MoveWindow(ctypes.c_void_p(self.hwnd), 0, 0, width, height, True)
            event.Skip()

        host.Bind(wx.EVT_SIZE, fit)
        host.Bind(wx.EVT_SET_FOCUS, lambda _e: user32.SetFocus(ctypes.c_void_p(self.hwnd)))
        self._subclass()

    # -- the window procedure ---------------------------------------------------

    def _subclass(self) -> None:
        user32 = ctypes.windll.user32
        comctl32 = ctypes.windll.comctl32
        lresult = ctypes.c_ssize_t
        proto = ctypes.WINFUNCTYPE(
            lresult, ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t,
            ctypes.c_size_t, ctypes.c_size_t,
        )  # fmt: skip
        comctl32.DefSubclassProc.restype = lresult
        comctl32.DefSubclassProc.argtypes = [
            ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t,
        ]  # fmt: skip
        comctl32.SetWindowSubclass.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_size_t,
        ]  # fmt: skip
        host = self.host
        frame = wx.GetTopLevelParent(host)

        def leave(forward: bool) -> None:
            if host:
                host.Navigate(wx.NavigationKeyEvent.IsForward if forward else 0)

        def to_questions() -> None:
            target = getattr(frame, "_widgets", {}).get("speech")
            if target:
                target.SetFocus()

        def down(key: int) -> bool:
            return bool(user32.GetKeyState(key) & 0x8000)

        def handle(h: int, msg: int, wparam: int, lparam: int) -> int | None:
            if msg == _WM_KEYDOWN:
                shift, ctrl, alt = down(0x10), down(0x11), down(0x12)
                if wparam == _VK_F6 and not ctrl and not alt:
                    if not shift:
                        wx.CallAfter(to_questions)
                    return 0
                if wparam == _VK_TAB and not ctrl and not self._process_tab:
                    wx.CallAfter(leave, not shift)
                    return 0
                if wparam == _VK_TAB and ctrl:
                    wx.CallAfter(leave, not shift)
                    return 0
                if self._on_key is not None and self._on_key(int(wparam), shift, ctrl, alt):
                    return 0
                if not self._rich and ctrl and not alt and wparam in (_VK_Z, _VK_Y):
                    redo = wparam == _VK_Y or shift
                    wx.CallAfter(self.redo if redo else self.undo)
                    return 0
                before = self._text_before_change()
                answer = comctl32.DefSubclassProc(h, msg, wparam, lparam)
                self._after_change(before)
                if wparam in (0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28):
                    self._stack.close_step()
                self._tell("key", int(wparam))
                return int(answer)
            if msg == _WM_CHAR:
                if wparam == _VK_TAB and not self._process_tab:
                    return 0
                if not self._rich and wparam in (0x1A, 0x19):  # Ctrl+Z, Ctrl+Y as characters
                    return 0
                before = self._text_before_change()
                answer = comctl32.DefSubclassProc(h, msg, wparam, lparam)
                self._after_change(before)
                return int(answer)
            if msg in (0x0300, 0x0302, 0x0303):  # WM_CUT, WM_PASTE, WM_CLEAR
                self._stack.close_step()
                before = self._text_before_change()
                answer = comctl32.DefSubclassProc(h, msg, wparam, lparam)
                self._after_change(before)
                self._stack.close_step()
                return int(answer)
            if msg == _WM_SETFOCUS:
                self._tell("focus", 0)
            elif msg == _WM_LBUTTONUP:
                self._stack.close_step()
            elif msg == _WM_NCDESTROY:
                comctl32.RemoveWindowSubclass(ctypes.c_void_p(h), self._callback, 1)
            return None

        def proc(h, msg, wparam, lparam, _id, _data):  # noqa: ANN001, ANN202
            try:
                answer = handle(h, msg, wparam, lparam)
            except Exception:  # noqa: BLE001 - a window procedure must never raise
                answer = None
            if answer is not None:
                return answer
            return comctl32.DefSubclassProc(h, msg, wparam, lparam)

        self._callback = proto(proc)
        _KEEP_ALIVE.append(self._callback)
        comctl32.SetWindowSubclass(ctypes.c_void_p(self.hwnd), self._callback, 1, 0)

    def _tell(self, what: str, value: int) -> None:
        if self._on_event is not None:
            with contextlib.suppress(Exception):
                self._on_event(what, value)

    #: Above this size the prototype keeps no undo history: recording a change
    #: reads the whole text, and that must not slow typing in a huge file.
    UNDO_TEXT_LIMIT = 4_000_000

    def _text_before_change(self) -> tuple[str, int] | None:
        if self._rich or self._replaying:
            return None
        text = self.get_text()
        if len(text) > self.UNDO_TEXT_LIMIT:
            return None
        return text, self.get_selection()[1]

    def _after_change(self, before: tuple[str, int] | None) -> None:
        if not self._send(self.hwnd, _EM_GETMODIFY):
            return
        self._send(self.hwnd, _EM_SETMODIFY, 0, 0)
        self._cache = None
        if before is None:
            return
        self._stack.record(before[0], self.get_text(), before[1], self.get_selection()[1])

    # -- the interface ----------------------------------------------------------

    def set_text(self, text: str) -> None:
        user32 = ctypes.windll.user32
        user32.SetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
        user32.SetWindowTextW(self.hwnd, to_native(text))
        self._send(self.hwnd, _EM_SETMODIFY, 0, 0)
        self._cache = None
        self._stack.clear()
        self.set_selection(0, 0)

    def get_text(self) -> str:
        if self._cache is None:
            user32 = ctypes.windll.user32
            user32.GetWindowTextLengthW.argtypes = [ctypes.c_void_p]
            length = user32.GetWindowTextLengthW(self.hwnd)
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
            user32.GetWindowTextW(self.hwnd, buffer, length + 1)
            self._cache = normalise(buffer.value)
        return self._cache

    def get_selection(self) -> tuple[int, int]:
        if self._rich:
            # RichEdit counts one position for a paragraph end, as the text does.
            return richfmt.selection(self.hwnd)
        start, end = ctypes.c_uint32(), ctypes.c_uint32()
        send = ctypes.windll.user32.SendMessageW
        send.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
        send(self.hwnd, _EM_GETSEL, ctypes.byref(start), ctypes.byref(end))
        lines = self._lines()
        return lines.to_text(start.value), lines.to_text(end.value)

    def set_selection(self, start: int, end: int) -> None:
        if self._rich:
            richfmt.select(self.hwnd, start, end)
        else:
            lines = self._lines()
            self._send(self.hwnd, _EM_SETSEL, lines.to_native(start), lines.to_native(end))
        self._send(self.hwnd, _EM_SCROLLCARET)

    def _replay(self, step: tuple[str, int] | None) -> bool:
        if step is None:
            return False
        text, caret = step
        self._replaying = True
        try:
            user32 = ctypes.windll.user32
            user32.SetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p]
            user32.SetWindowTextW(self.hwnd, to_native(text))
            self._send(self.hwnd, _EM_SETMODIFY, 0, 0)
            self._cache = None
            self.set_selection(caret, caret)
        finally:
            self._replaying = False
        return True

    def undo(self) -> bool:
        if self._rich:
            return bool(self._send(self.hwnd, _EM_UNDO))
        return self._replay(self._stack.undo(self.get_text()))

    def redo(self) -> bool:
        if self._rich:
            return bool(self._send(self.hwnd, _EM_REDO))
        return self._replay(self._stack.redo(self.get_text()))

    def undo_depth(self) -> int:
        return self._stack.depth()

    def set_read_only(self, read_only: bool) -> None:
        self._send(self.hwnd, richfmt.EM_SETREADONLY, 1 if read_only else 0, 0)

    def focus(self) -> None:
        ctypes.windll.user32.SetFocus(ctypes.c_void_p(self.hwnd))


def create(parent: wx.Window, kind: str, **options: Any) -> Surface:
    """Build one candidate surface. Options: read_only, wrap, border, process_tab."""
    if kind in ("rich50", "wxplain"):
        options.pop("on_key", None)
        options.pop("on_event", None)
        options.pop("name", None)
        return WxSurface(parent, kind, **options)
    if kind in ("rich20", "rawedit"):
        return NativeSurface(parent, kind, **options)
    raise ValueError(f"unknown surface kind {kind}")
