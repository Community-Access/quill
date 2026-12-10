"""Optional Graphics Capture frame provider, never a desktop crop fallback.

It is deliberately not wired into the distributed recorder until native
Windows tests establish isolation, closure, dialog use and encoding timing.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from threading import Event, Lock
from typing import Any

from quill.core.capture_window_group import WindowIdentity


@dataclass(frozen=True)
class IsolatedFrame:
    pixels: bytes
    width: int
    height: int
    timestamp: int


def identify_window(hwnd: int) -> WindowIdentity | None:
    """Read the executable and process creation time for the exact handle."""
    import psutil
    import win32gui
    import win32process

    try:
        if not win32gui.IsWindow(hwnd):
            return None
        _thread, pid = win32process.GetWindowThreadProcessId(hwnd)
        process = psutil.Process(pid)
        identity = WindowIdentity(hwnd, pid, process.create_time(), process.exe())
        if win32process.GetWindowThreadProcessId(hwnd)[1] != pid:
            return None
        return identity if identity.image_path else None
    except (OSError, psutil.Error, win32gui.error):
        return None


class IsolatedWindowFeed:
    """Latest BGRA frame from an exact HWND, with no capture widening."""

    def __init__(
        self,
        identity: WindowIdentity,
        *,
        identify: Callable[[int], WindowIdentity | None] = identify_window,
        provider: Callable[..., Any] | None = None,
    ):
        self.identity = identity
        self.identify = identify
        self.provider = provider
        self.closed = Event()
        self._lock = Lock()
        self._frame: IsolatedFrame | None = None
        self._control: Any = None

    def start(self) -> None:
        if self._control is not None or self.closed.is_set():
            raise RuntimeError("This capture feed cannot be reused.")
        if self.identify(self.identity.hwnd) != self.identity:
            raise RuntimeError("The selected window changed. Choose it again.")
        provider = self.provider
        if provider is None:
            from windows_capture import WindowsCapture

            provider = WindowsCapture

        target = provider(window_hwnd=self.identity.hwnd, secondary_window=False)

        @target.event
        def on_frame_arrived(frame, control):
            if self.closed.is_set() or self.identify(self.identity.hwnd) != self.identity:
                self._close_frame_gate()
                control.stop()
                return
            width, height = int(frame.width), int(frame.height)
            # Copy before the callback returns its native mapped resource.
            if not (0 < width <= 8192 and 0 < height <= 8192):
                self._close_frame_gate()
                control.stop()
                return
            if getattr(frame.frame_buffer, "shape", None) != (height, width, 4):
                self._close_frame_gate()
                control.stop()
                return
            pixels = frame.frame_buffer.tobytes(order="C")
            if len(pixels) != width * height * 4:
                self._close_frame_gate()
                control.stop()
                return
            with self._lock:
                if not self.closed.is_set():
                    self._frame = IsolatedFrame(pixels, width, height, int(frame.timespan))

        @target.event
        def on_closed():
            self._close_frame_gate()

        self._control = target.start_free_threaded()

    def _close_frame_gate(self) -> None:
        self.closed.set()
        with self._lock:
            self._frame = None

    def latest(self) -> IsolatedFrame | None:
        if self.identify(self.identity.hwnd) != self.identity:
            self._close_frame_gate()
            return None
        with self._lock:
            return None if self.closed.is_set() else self._frame

    def stop(self) -> None:
        self._close_frame_gate()
        if self._control is not None:
            control, self._control = self._control, None
            if not control.is_finished():
                control.stop()
