"""Hear every clipboard change on Windows, without polling (parity.md section 6, Part 2).

:class:`ClipboardListener` runs one hidden **message-only window** on its own
thread and registers it with ``AddClipboardFormatListener``, so Windows posts
``WM_CLIPBOARDUPDATE`` whenever anything changes the clipboard. A burst of
changes (programs often set several formats one after another) is coalesced
with a short timer, so one copy is read once, after its owner has let go.

:func:`read_capture` then reads what the change left, in this order and with
these promises:

* the **privacy markers** first (:func:`clipboard_privacy.clipboard_is_private`);
  a marked copy's content is **never read** at all -- the capture comes back
  empty and marked;
* a file list (``CF_HDROP``) or Unicode text, with the text's size checked
  from the memory block **before** it is copied out, so an enormous copy is
  measured, not loaded;
* failing those, a picture (``CF_DIB``, which Windows makes from any bitmap a
  program copies), measured the same way against
  :data:`~quill.core.clipboard_history.images.MAX_IMAGE_BYTES`. Text wins when
  a program offers both, because a copied spreadsheet range is text with a
  picture of itself attached;
* the clipboard **owner's** program name, and the clipboard sequence number
  that identifies Inkwell's own writes.

:func:`read_context` describes the window in front: its program, title and
class, and whether UI Automation says the focused field is a password field.

The callbacks run on the listener thread; a wx caller hops to the UI thread
with ``wx.CallAfter``. Never raises out of the window procedure.

Windows-only, wx-free.
"""

from __future__ import annotations

import ctypes
import functools
import logging
import threading
import time
from collections.abc import Callable
from ctypes import wintypes
from typing import Any

from quill.core.clipboard_history.images import MAX_IMAGE_BYTES
from quill.core.clipboard_history.privacy import CaptureContext, ClipboardCapture

logger = logging.getLogger(__name__)

__all__ = ["ClipboardListener", "read_capture", "read_context"]

WM_CLOSE = 0x0010
WM_DESTROY = 0x0002
WM_TIMER = 0x0113
WM_CLIPBOARDUPDATE = 0x031D
HWND_MESSAGE = -3

CF_DIB = 8
CF_UNICODETEXT = 13
CF_HDROP = 15

#: How long to wait after the last change in a burst before reading it.
COALESCE_MS = 60
_TIMER_ID = 1
_OPEN_ATTEMPTS = 5
_OPEN_RETRY_S = 0.02

LRESULT = ctypes.c_ssize_t
WNDPROC = ctypes.WINFUNCTYPE(
    LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
)


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.UINT),
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HANDLE),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
        ("hIconSm", wintypes.HICON),
    ]


@functools.cache
def _user32() -> Any:
    """A private user32 handle, so these argtypes never leak into other modules."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.DefWindowProcW.argtypes = [
        wintypes.HWND,
        wintypes.UINT,
        wintypes.WPARAM,
        wintypes.LPARAM,
    ]
    user32.DefWindowProcW.restype = LRESULT
    user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
    user32.RegisterClassExW.restype = wintypes.ATOM
    user32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]
    user32.CreateWindowExW.argtypes = [
        wintypes.DWORD,
        wintypes.LPCWSTR,
        wintypes.LPCWSTR,
        wintypes.DWORD,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.HWND,
        wintypes.HMENU,
        wintypes.HINSTANCE,
        wintypes.LPVOID,
    ]
    user32.CreateWindowExW.restype = wintypes.HWND
    user32.DestroyWindow.argtypes = [wintypes.HWND]
    user32.AddClipboardFormatListener.argtypes = [wintypes.HWND]
    user32.AddClipboardFormatListener.restype = wintypes.BOOL
    user32.RemoveClipboardFormatListener.argtypes = [wintypes.HWND]
    user32.GetMessageW.argtypes = [
        ctypes.POINTER(wintypes.MSG),
        wintypes.HWND,
        wintypes.UINT,
        wintypes.UINT,
    ]
    user32.GetMessageW.restype = wintypes.BOOL
    user32.TranslateMessage.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(wintypes.MSG)]
    user32.DispatchMessageW.restype = LRESULT
    user32.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user32.PostMessageW.restype = wintypes.BOOL
    user32.PostQuitMessage.argtypes = [ctypes.c_int]
    user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, ctypes.c_void_p]
    user32.SetTimer.restype = ctypes.c_size_t
    user32.KillTimer.argtypes = [wintypes.HWND, ctypes.c_size_t]
    user32.GetClipboardSequenceNumber.restype = wintypes.DWORD
    user32.GetClipboardOwner.restype = wintypes.HWND
    return user32


class ClipboardListener:
    """A hidden window that calls *on_change* once per clipboard change (coalesced)."""

    def __init__(self, on_change: Callable[[], None], *, coalesce_ms: int = COALESCE_MS) -> None:
        self._on_change = on_change
        self._coalesce_ms = max(0, coalesce_ms)
        self._thread: threading.Thread | None = None
        self._ready = threading.Event()
        self._hwnd = 0
        self._started_ok = False
        self._class_name = f"QuillInkwellClipboardListener{id(self):x}"
        self._user32: Any = None
        self._proc: Any = None  # kept alive for as long as the window exists

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive() and self._started_ok

    def start(self, timeout_s: float = 2.0) -> bool:
        """Create the window and start listening; False when Windows refused."""
        if self.running:
            return True
        self._ready.clear()
        self._thread = threading.Thread(
            target=self._run, name="inkwell-clipboard-listener", daemon=True
        )
        self._thread.start()
        self._ready.wait(timeout_s)
        return self._started_ok

    def stop(self, timeout_s: float = 2.0) -> None:
        """Stop listening and close the window. Safe to call twice."""
        thread = self._thread
        if thread is None:
            return
        if self._hwnd and self._user32 is not None:
            self._user32.PostMessageW(self._hwnd, WM_CLOSE, 0, 0)
        thread.join(timeout_s)
        self._thread = None

    def _window_proc(self, hwnd: int, message: int, wparam: int, lparam: int) -> int:
        user32 = self._user32
        try:
            if message == WM_CLIPBOARDUPDATE:
                if self._coalesce_ms:
                    user32.SetTimer(hwnd, _TIMER_ID, self._coalesce_ms, None)
                else:
                    self._fire()
                return 0
            if message == WM_TIMER and wparam == _TIMER_ID:
                user32.KillTimer(hwnd, _TIMER_ID)
                self._fire()
                return 0
            if message == WM_CLOSE:
                user32.RemoveClipboardFormatListener(hwnd)
                user32.DestroyWindow(hwnd)
                return 0
            if message == WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
        except Exception:  # noqa: BLE001 - nothing may escape a window procedure
            logger.exception("Clipboard listener message failed")
            return 0
        return int(user32.DefWindowProcW(hwnd, message, wparam, lparam))

    def _fire(self) -> None:
        try:
            self._on_change()
        except Exception:  # noqa: BLE001 - one bad callback must not stop listening
            logger.exception("Clipboard change handler failed")

    def _run(self) -> None:
        try:
            user32 = _user32()
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
            kernel32.GetModuleHandleW.restype = wintypes.HMODULE
            self._user32 = user32
            instance = kernel32.GetModuleHandleW(None)
            self._proc = WNDPROC(self._window_proc)
            window_class = WNDCLASSEXW()
            window_class.cbSize = ctypes.sizeof(WNDCLASSEXW)
            window_class.lpfnWndProc = self._proc
            window_class.hInstance = instance
            window_class.lpszClassName = self._class_name
            if not user32.RegisterClassExW(ctypes.byref(window_class)):
                logger.warning(
                    "Clipboard listener: RegisterClassExW failed (%s)", ctypes.get_last_error()
                )
                return
            try:
                hwnd = user32.CreateWindowExW(
                    0, self._class_name, "Inkwell clipboard", 0, 0, 0, 0, 0,
                    wintypes.HWND(HWND_MESSAGE), None, instance, None,
                )  # fmt: skip
                if not hwnd:
                    logger.warning(
                        "Clipboard listener: CreateWindowExW failed (%s)", ctypes.get_last_error()
                    )
                    return
                self._hwnd = int(hwnd)
                if not user32.AddClipboardFormatListener(hwnd):
                    logger.warning("Clipboard listener: AddClipboardFormatListener failed")
                    user32.DestroyWindow(hwnd)
                    return
                self._started_ok = True
                self._ready.set()
                message = wintypes.MSG()
                while user32.GetMessageW(ctypes.byref(message), None, 0, 0) > 0:
                    user32.TranslateMessage(ctypes.byref(message))
                    user32.DispatchMessageW(ctypes.byref(message))
            finally:
                user32.UnregisterClassW(self._class_name, instance)
        except Exception:  # noqa: BLE001 - a listener that cannot start says so, once
            logger.exception("Clipboard listener could not start")
        finally:
            self._started_ok = False
            self._hwnd = 0
            self._ready.set()


def _win32clipboard() -> Any:
    import win32clipboard  # noqa: PLC0415 - optional Windows dependency

    return win32clipboard


def _open(api: Any) -> bool:
    for attempt in range(_OPEN_ATTEMPTS):
        try:
            api.OpenClipboard()
            return True
        except Exception:  # noqa: BLE001 - another program holds it; try again shortly
            if attempt + 1 < _OPEN_ATTEMPTS:
                time.sleep(_OPEN_RETRY_S)
    return False


def _text_chars(api: Any) -> int:
    """How many characters the clipboard's Unicode text holds, from its block size."""
    try:
        handle = int(api.GetClipboardDataHandle(CF_UNICODETEXT))
    except Exception:  # noqa: BLE001
        return -1
    if not handle:
        return -1
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GlobalSize.argtypes = [ctypes.c_void_p]
    kernel32.GlobalSize.restype = ctypes.c_size_t
    return max(0, int(kernel32.GlobalSize(handle)) // 2 - 1)


def _image_bytes(api: Any) -> int:
    """How many bytes the clipboard's picture (``CF_DIB``) takes, from its block size."""
    try:
        handle = int(api.GetClipboardDataHandle(CF_DIB))
    except Exception:  # noqa: BLE001
        return -1
    if not handle:
        return -1
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.GlobalSize.argtypes = [ctypes.c_void_p]
    kernel32.GlobalSize.restype = ctypes.c_size_t
    return max(0, int(kernel32.GlobalSize(handle)))


def read_capture(
    max_chars: int,
    *,
    api: Any = None,
    is_private: Callable[[], bool] | None = None,
    sequence: Callable[[], int] | None = None,
    owner_process: Callable[[], str] | None = None,
    measure: Callable[[Any], int] | None = None,
    measure_image: Callable[[Any], int] | None = None,
) -> tuple[ClipboardCapture, str, bool] | None:
    """``(capture, owner program, marked private)`` for the clipboard now, or None.

    None means the clipboard could not be opened (another program held it
    throughout the retries). A private copy returns an empty capture: its
    content is never read. The keyword arguments are seams for tests.
    """
    if is_private is None:
        from quill.platform.windows.clipboard_privacy import clipboard_is_private

        is_private = clipboard_is_private
    sequence_of = sequence or _sequence
    owner_of = owner_process or _owner_process
    seq = sequence_of()
    owner = owner_of()
    if is_private():
        return ClipboardCapture(sequence=seq), owner, True
    clipboard = api if api is not None else _win32clipboard()
    if not _open(clipboard):
        return None
    try:
        if clipboard.IsClipboardFormatAvailable(CF_HDROP):
            files = clipboard.GetClipboardData(CF_HDROP)
            paths = tuple(str(path) for path in files) if isinstance(files, (tuple, list)) else ()
            return ClipboardCapture(files=paths, sequence=seq), owner, False
        if not clipboard.IsClipboardFormatAvailable(CF_UNICODETEXT):
            if clipboard.IsClipboardFormatAvailable(CF_DIB):
                return _read_image(clipboard, measure_image or _image_bytes, seq), owner, False
            return ClipboardCapture(sequence=seq), owner, False
        size = (measure or _text_chars)(clipboard)
        if size > max_chars:
            # Measured, not loaded: too large to keep, so it is never copied out.
            return ClipboardCapture(sequence=seq, text_chars=size), owner, False
        value = clipboard.GetClipboardData(CF_UNICODETEXT)
        text = value if isinstance(value, str) else ""
        return ClipboardCapture(text=text, sequence=seq, text_chars=len(text)), owner, False
    except Exception:  # noqa: BLE001 - a format that vanished mid-read is simply not there
        return ClipboardCapture(sequence=seq), owner, False
    finally:
        try:
            clipboard.CloseClipboard()
        except Exception:  # noqa: BLE001
            pass


def _read_image(clipboard: Any, measure: Callable[[Any], int], seq: int) -> ClipboardCapture:
    """The open clipboard's picture; measured first, and never loaded when too large."""
    size = measure(clipboard)
    if size > MAX_IMAGE_BYTES:
        return ClipboardCapture(sequence=seq, image_bytes=size)
    value = clipboard.GetClipboardData(CF_DIB)
    data = bytes(value) if isinstance(value, (bytes, bytearray, memoryview)) else b""
    return ClipboardCapture(sequence=seq, image=data, image_bytes=len(data))


def _sequence() -> int:
    try:
        return int(_user32().GetClipboardSequenceNumber())
    except Exception:  # noqa: BLE001
        return 0


def _owner_process() -> str:
    try:
        from quill.platform.windows.foreground import window_process_name

        return window_process_name(int(_user32().GetClipboardOwner() or 0))
    except Exception:  # noqa: BLE001
        return ""


def _password_field() -> bool | None:
    """Whether UI Automation marks the focused field as a password field; None if unknown."""
    try:
        from quill.platform.windows.com_apartment import mta
        from quill.platform.windows.external_target import capture_uia_focus

        with mta():
            element = capture_uia_focus()
    except Exception:  # noqa: BLE001
        return None
    return None if element is None else bool(element.is_password)


def read_context(
    owner_process: str,
    marked_private: bool,
    *,
    foreground: Callable[[], Any] | None = None,
    password_field: Callable[[], bool | None] | None = None,
) -> CaptureContext:
    """Where a copy came from: the clipboard owner and the window in front."""
    if foreground is None:
        from quill.platform.windows.foreground import foreground_window_info

        foreground = foreground_window_info
    front = foreground()
    probe = password_field or _password_field
    return CaptureContext(
        owner_process=owner_process,
        foreground_process=str(getattr(front, "process_name", "") or ""),
        foreground_title=str(getattr(front, "title", "") or ""),
        foreground_class=str(getattr(front, "window_class", "") or ""),
        password_field=probe(),
        marked_private=marked_private,
    )
