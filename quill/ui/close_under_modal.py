"""Closing a main window while one of its modal dialogs is still open.

**The bug (2026-12-29, signed Cast 2.0.1 and Radio 4.0.1).** On a fresh
profile each app opens a question at first start -- Cast's welcome, Radio's
"Download Audiobook List". A ``WM_CLOSE`` posted to the *main* window while
that question was up (the taskbar button's Close window, an installer or
updater asking the app to close, Windows ending the session) reached the main
window's close handler even though the window was disabled by the modal. The
handler did what a close does -- stopped playback, removed the tray icon,
released the global keys, took the side windows down -- and then let the close
through. But wx will not take a top-level window down from under its own modal
dialog (``Close()`` answers False there even after ``Skip``), so the window was
left half shut down while the question's event loop kept the process alive:
no tray icon, no taskbar button, no way to reach it but Task Manager. Answering
the question first and then closing worked, which is why it went unnoticed:
Alt+F4 goes to the dialog, never to the window behind it.

**The rule.** A close that arrives while the window owns an open modal ends the
modal as Cancel (exactly what Escape would have done), vetoes *this* close, and
asks for the close again a moment later (``CallLater``, not ``CallAfter``: a
dialog's loop drains every pending event before it returns, so a close that
re-posted itself with ``CallAfter`` would keep the loop it is waiting for from
ever ending). It is asked again until ``ShowModal`` has returned and its caller
has finished with the answer. The
repeated close then takes the ordinary path, with every one of the app's own
choices intact: close to tray, the close-confirm question, the save prompts.
Nothing is shown from inside the close handler (the wxMSW rule
``AppShellFrame.handle_app_close`` documents); a close that cannot be vetoed
(the OS ending the session) ends the modals and carries on at once.

Every main window binds its close through :func:`bind_close` (or, on the
shared shell, ``AppShellFrame.bind_app_close``), which asks
:func:`defer_close_for_modal` before the app's own handler runs; the companion
apps on ``AppShellFrame.handle_app_close`` get the same question there, and
QUILL's ``MainFrame._on_close`` asks it first.
"""

from __future__ import annotations

import logging
import sys
from typing import Any

logger = logging.getLogger(__name__)

#: How many times in a row one window's close may wait for its modals. A
#: question whose answer opens another question is waited out the same way;
#: past this, the modal is one we cannot end (a native Yes/No box has no
#: Cancel), and the window stays open rather than shut down underneath it.
MAX_DEFERRALS = 40
#: Milliseconds between one waiting close and the next: 40 of them is two
#: seconds, ample for a cancelled dialog's caller to finish with the answer.
RETRY_MS = 50

_DEFERRALS_ATTR = "_quill_close_modal_deferrals"
_WIN32_DIALOG_CLASS = "#32770"  # MessageBox, the common file dialogs, TaskDialog
_WM_COMMAND = 0x0111
_WM_CLOSE = 0x0010
_IDCANCEL = 2


def _same_window(one: Any, other: Any) -> bool:
    if one is other:
        return True
    try:
        handle = one.GetHandle()
        return bool(handle) and handle == other.GetHandle()
    except Exception:  # noqa: BLE001 - no handle to compare: not the same window
        return False


def _owned_by(dialog: Any, frame: Any, app_top: Any) -> bool:
    """Whether closing *frame* takes *dialog* with it.

    Through every parent, top-level ones included: a modal opened from a side
    window that belongs to the main window goes when the main window goes. A
    dialog with no parent at all is owned, on Windows, by the app's top window,
    so it counts only when *frame* is that window.
    """
    try:
        parent = dialog.GetParent()
        if parent is None:
            return app_top is not None and _same_window(app_top, frame)
        while parent is not None:
            if _same_window(parent, frame):
                return True
            parent = parent.GetParent()
    except Exception:  # noqa: BLE001 - a half-torn-down window owns nothing
        return False
    return False


def open_modals(frame: Any) -> list[Any]:
    """The wx dialogs running a modal loop that closing *frame* would orphan.

    Includes one that has been ended but whose ``ShowModal`` has not returned
    yet (``IsModal`` stays True until it does), so a repeated close keeps
    waiting for the caller to finish with the answer.
    """
    try:
        import wx
    except Exception:  # noqa: BLE001 - no wx, no modals
        return []
    if not isinstance(frame, wx.Window):
        return []
    try:
        app = wx.GetApp()
        app_top = app.GetTopWindow() if app is not None else None
        candidates = list(wx.GetTopLevelWindows())
    except Exception:  # noqa: BLE001 - nothing to inspect
        return []
    found: list[Any] = []
    for window in candidates:
        try:
            if _same_window(window, frame) or not isinstance(window, wx.Dialog):
                continue
            if window.IsModal() and _owned_by(window, frame, app_top):
                found.append(window)
        except Exception:  # noqa: BLE001 - a dead window is not open
            continue
    return found


def _native_owned_dialogs(frame: Any) -> list[int]:
    """Visible standard dialogs (message boxes, file pickers) owned by *frame*.

    These never enter wx's window list, so they are found through Win32: a
    window of the standard dialog class whose owner is *frame*. Looked for
    only while *frame* is disabled, which is what any modal does to it.
    """
    if sys.platform != "win32":
        return []
    try:
        import ctypes
        from ctypes import wintypes

        import wx

        if not isinstance(frame, wx.Window) or frame.IsEnabled():
            return []
        owner = int(frame.GetHandle())
        user32 = ctypes.windll.user32
        found: list[int] = []
        enum_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def _visit(hwnd: int, _lparam: int) -> bool:
            try:
                if user32.GetWindow(hwnd, 4) != owner:  # GW_OWNER
                    return True
                if not user32.IsWindowVisible(hwnd):
                    return True
                name = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, name, 64)
                if name.value == _WIN32_DIALOG_CLASS:
                    found.append(int(hwnd))
            except Exception:  # noqa: BLE001 - keep enumerating
                pass
            return True

        user32.EnumThreadWindows(ctypes.windll.kernel32.GetCurrentThreadId(), enum_proc(_visit), 0)
        return found
    except Exception:  # noqa: BLE001 - finding native dialogs is best effort
        return []


def end_open_modals(frame: Any) -> int:
    """End every modal *frame* owns, as Cancel. Returns how many were open.

    Each wx dialog still on screen gets ``EndModal(wx.ID_CANCEL)``: the answer
    its Cancel button and Escape give, so the caller's own cancel branch runs.
    A native box gets the Cancel command a press of Escape sends; one without a
    Cancel button ignores it, and stays.
    """
    dialogs = open_modals(frame)
    if dialogs:
        import wx

        wx_handles: set[int] = set()
        for dialog in dialogs:
            try:
                wx_handles.add(int(dialog.GetHandle()))
                if dialog.IsShown():  # hidden: already ended, still unwinding
                    dialog.EndModal(wx.ID_CANCEL)
            except Exception:  # noqa: BLE001 - one dialog must not keep the rest open
                logger.debug("could not end a modal dialog for close", exc_info=True)
    else:
        wx_handles = set()
    native = [h for h in _native_owned_dialogs(frame) if h not in wx_handles]
    if native:
        import ctypes

        for hwnd in native:
            try:
                ctypes.windll.user32.PostMessageW(hwnd, _WM_COMMAND, _IDCANCEL, 0)
            except Exception:  # noqa: BLE001 - best effort
                pass
    return len(dialogs) + len(native)


def _close_again(frame: Any) -> None:
    try:
        if frame:
            frame.Close()
    except Exception:  # noqa: BLE001 - a window already gone needs no close
        logger.debug("deferred close after a modal failed", exc_info=True)


def defer_close_for_modal(frame: Any, event: Any) -> bool:
    """Call first in a main window's ``EVT_CLOSE`` handler.

    True means a modal was open: it has been ended as Cancel, this close is
    vetoed, and the close will be asked for again once the modal has unwound
    -- the handler must return without doing anything else. False means carry
    on as usual: no modal was open, or the close cannot be vetoed (Windows
    ending the session), in which case the modals have been ended already.
    """
    try:
        can_veto = bool(event.CanVeto())
    except Exception:  # noqa: BLE001 - an event that cannot say is vetoable
        can_veto = True
    count = end_open_modals(frame)
    if not count:
        _set_deferrals(frame, 0)
        return False
    if not can_veto:
        return False
    deferrals = _deferrals(frame) + 1
    event.Veto()
    if deferrals > MAX_DEFERRALS:
        # Not ending: a question we cannot answer for the user. Keep the window
        # whole rather than shut it down under the question.
        logger.warning("close left open: a modal dialog would not end")
        _set_deferrals(frame, 0)
        return True
    _set_deferrals(frame, deferrals)
    import wx

    wx.CallLater(RETRY_MS, _close_again, frame)
    return True


def bind_close(window: Any, handler: Any = None) -> None:
    """Bind *window*'s ``EVT_CLOSE`` to *handler*, behind :func:`defer_close_for_modal`.

    The app's handler runs only for a close no modal is in the way of, so its
    teardown is never done underneath an open question. With no *handler* the
    close goes on as wx closes the window.
    """
    import wx

    def _on_close(event: Any) -> None:
        if defer_close_for_modal(window, event):
            return
        if handler is None:
            event.Skip()
        else:
            handler(event)

    window.Bind(wx.EVT_CLOSE, _on_close)


def _deferrals(frame: Any) -> int:
    try:
        return int(getattr(frame, _DEFERRALS_ATTR, 0) or 0)
    except Exception:  # noqa: BLE001
        return 0


def _set_deferrals(frame: Any, value: int) -> None:
    try:
        setattr(frame, _DEFERRALS_ATTR, value)
    except Exception:  # noqa: BLE001 - a wrapper that refuses attributes still closes
        pass


__all__ = [
    "MAX_DEFERRALS",
    "RETRY_MS",
    "bind_close",
    "defer_close_for_modal",
    "end_open_modals",
    "open_modals",
]
