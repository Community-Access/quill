"""Follow a reviewed app's foreground window without ever reading its desktop."""

from __future__ import annotations

from collections.abc import Callable
from threading import Event

from quill.core.capture_window_group import WindowGroup, WindowIdentity
from quill.platform.windows.isolated_capture import (
    IsolatedFrame,
    IsolatedWindowFeed,
    identify_window,
)


def foreground_window() -> int:
    import win32gui

    return int(win32gui.GetForegroundWindow())


def fit_frame(frame: IsolatedFrame, width: int, height: int) -> IsolatedFrame:
    """Fit a switched window onto the original canvas; letterbox black."""
    if (width, height) == (frame.width, frame.height):
        return frame
    from PIL import Image

    image = Image.frombytes("RGBA", (frame.width, frame.height), frame.pixels, "raw", "BGRA")
    image.thumbnail((width, height), Image.Resampling.BILINEAR)
    background = Image.new("RGBA", (width, height), (0, 0, 0, 255))
    background.paste(image, ((width - image.width) // 2, (height - image.height) // 2))
    return IsolatedFrame(
        background.tobytes("raw", "BGRA"),
        width,
        height,
        frame.timestamp,
    )


class IsolatedGroupFeed:
    """Keep at most one native feed and one previously approved frame."""

    def __init__(
        self,
        group: WindowGroup,
        *,
        identify: Callable[[int], WindowIdentity | None] = identify_window,
        foreground: Callable[[], int] = foreground_window,
        make_feed: Callable[[WindowIdentity], IsolatedWindowFeed] | None = None,
        on_switch: Callable[[WindowIdentity], None] | None = None,
    ) -> None:
        self.group = group
        self.identify = identify
        self.foreground = foreground
        self.make_feed = make_feed or (
            lambda identity: IsolatedWindowFeed(identity, identify=identify)
        )
        self.on_switch = on_switch
        self.closed = Event()
        self._current: WindowIdentity | None = None
        self._feed: IsolatedWindowFeed | None = None
        self._last: IsolatedFrame | None = None
        self._canvas: tuple[int, int] | None = None
        self._slate: IsolatedFrame | None = None
        self._notified: WindowIdentity | None = None

    def start(self) -> None:
        if self.closed.is_set() or self._feed is not None:
            raise RuntimeError("This app-group feed cannot be reused.")
        candidates = [
            identity for identity in self.group.windows if self.identify(identity.hwnd) == identity
        ]
        if not candidates:
            raise RuntimeError("None of the reviewed app windows is still available.")
        foreground = self.foreground()
        initial = next((item for item in candidates if item.hwnd == foreground), candidates[0])
        self._switch(initial)

    def _switch(self, identity: WindowIdentity) -> None:
        if self._feed is not None:
            self._feed.stop()
        self._current, self._feed = None, None
        self._last = None
        feed = self.make_feed(identity)
        feed.start()
        self._current, self._feed = identity, feed

    def latest(self) -> IsolatedFrame | None:
        if self.closed.is_set() or self._feed is None:
            return None
        foreground = self.identify(self.foreground())
        if foreground is not None and self.group.allows(foreground) and foreground != self._current:
            try:
                self._switch(foreground)
            except (RuntimeError, OSError):
                self.stop()
                return None
        if self._feed is None:
            return None
        frame = self._feed.latest()
        if self._feed.closed.is_set():
            # End rather than freeze indefinitely after a target disappeared.
            self.stop()
            return None
        if self._canvas is None and frame is not None:
            self._canvas = frame.width, frame.height
            self._slate = IsolatedFrame(
                bytes((0, 0, 0, 255)) * (frame.width * frame.height), *self._canvas, 0
            )
        if foreground is None or not self.group.allows(foreground) or foreground != self._current:
            return self._slate
        if frame is not None:
            assert self._canvas is not None
            if self._current is not None and self._notified != self._current:
                self._notified = self._current
                if self.on_switch is not None:
                    self.on_switch(self._current)
            self._last = fit_frame(frame, *self._canvas)
        return self._last or self._slate

    def stop(self) -> None:
        self.closed.set()
        self._last = None
        if self._feed is not None:
            self._feed.stop()
            self._feed = None
