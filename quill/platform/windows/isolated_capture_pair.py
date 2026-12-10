"""Compose two fixed, independently verified Windows Graphics Capture feeds."""

from __future__ import annotations

import time
from collections.abc import Callable
from threading import Event

from quill.core.capture_window_group import PAIR_CANVAS, WindowIdentity, WindowPair
from quill.platform.windows.isolated_capture import (
    IsolatedFrame,
    IsolatedWindowFeed,
    identify_window,
)


def visible_window(hwnd: int) -> bool:
    import win32gui

    return bool(win32gui.IsWindowVisible(hwnd) and not win32gui.IsIconic(hwnd))


class IsolatedPairFeed:
    """Letterbox each approved feed in its own slot; never sample desktop pixels."""

    def __init__(
        self,
        pair: WindowPair,
        *,
        require_both: bool = True,
        identify: Callable[[int], WindowIdentity | None] = identify_window,
        visible: Callable[[int], bool] = visible_window,
        make_feed: Callable[[WindowIdentity], IsolatedWindowFeed] | None = None,
        on_status: Callable[[str, bool], None] | None = None,
        retired: set[WindowIdentity] | None = None,
        canvas: tuple[int, int] = PAIR_CANVAS,
    ) -> None:
        self.pair = pair
        self.require_both = require_both
        self.identify = identify
        self.visible = visible
        self.make_feed = make_feed or (
            lambda identity: IsolatedWindowFeed(identity, identify=identify)
        )
        self.on_status = on_status
        self.retired = retired if retired is not None else set()
        self.canvas = canvas
        self.closed = Event()
        self._feeds: list[IsolatedWindowFeed | None] = [None, None]
        self._last_frames: tuple[IsolatedFrame | None, IsolatedFrame | None] = (None, None)
        self._composite: IsolatedFrame | None = None
        self._ready = False
        self._active: tuple[bool, bool] | None = None
        self._pre_minimize: list[IsolatedFrame | None] = [None, None]

    def start(self) -> None:
        if self.closed.is_set():
            raise RuntimeError("This two-window feed cannot be reused.")
        if any(self._feeds):
            raise RuntimeError("This two-window feed has already started.")
        try:
            for index, identity in enumerate(self.pair.windows):
                if identity in self.retired or self.identify(identity.hwnd) != identity:
                    self.retired.add(identity)
                    if self.require_both:
                        raise RuntimeError(
                            f"The {('left', 'right')[index]} window changed. Choose it again."
                        )
                    continue
                if self.require_both and not self.visible(identity.hwnd):
                    raise RuntimeError(
                        f"Restore the {('left', 'right')[index]} window before recording."
                    )
                feed = self._feeds[index] = self.make_feed(identity)
                try:
                    feed.start()
                except (RuntimeError, OSError):
                    # After Hide/Show or resume, the other approved window is
                    # still useful even if this particular provider won't open.
                    if self.require_both:
                        raise
                    self.retired.add(identity)
                    feed.stop()
                    self._feeds[index] = None
        except BaseException:
            self.stop()
            raise

    def _read(self, index: int) -> IsolatedFrame | None:
        feed = self._feeds[index]
        if feed is None:
            return None
        identity = self.pair.windows[index]
        if feed.closed.is_set() or self.identify(identity.hwnd) != identity:
            self.retired.add(identity)
            self._feeds[index] = None
            feed.stop()
            return None
        if not self.visible(identity.hwnd):
            # Leave a stale previously selected picture black until a frame
            # from the restored window arrives.
            self._pre_minimize[index] = feed.latest()
            return None
        frame = feed.latest()
        # Check again after retrieving pixels; do not show a cached frame if
        # capture lost or the window went away during that read.
        if feed.closed.is_set() or self.identify(identity.hwnd) != identity:
            self.retired.add(identity)
            self._feeds[index] = None
            feed.stop()
            return None
        if frame is self._pre_minimize[index]:
            return None
        if not self.visible(identity.hwnd):
            self._pre_minimize[index] = frame
            return None
        self._pre_minimize[index] = None
        return frame

    def latest(self) -> IsolatedFrame | None:
        if self.closed.is_set():
            return None
        from PIL import Image

        frames = (self._read(0), self._read(1))
        active = (frames[0] is not None, frames[1] is not None)
        if not self._ready and self.require_both and not all(active):
            return None
        if self._active is not None and self.on_status is not None:
            for index, (old, current) in enumerate(zip(self._active, active, strict=True)):
                if old != current:
                    position = ("Left", "Right")[index]
                    self.on_status(
                        f"{position} window resumed."
                        if current
                        else f"{position} window unavailable; its slot is black.",
                        False,
                    )
        self._ready, self._active = True, active
        if self._composite is not None and all(
            a is b for a, b in zip(frames, self._last_frames, strict=True)
        ):
            return self._composite
        width, height = self.canvas
        half = width // 2
        image = Image.new("RGBA", (width, height), (0, 0, 0, 255))
        for slot, frame in enumerate(frames):
            if frame is None:
                continue
            source = Image.frombytes(
                "RGBA", (frame.width, frame.height), frame.pixels, "raw", "BGRA"
            )
            source.thumbnail((half, height), Image.Resampling.BILINEAR)
            image.paste(
                source, (slot * half + (half - source.width) // 2, (height - source.height) // 2)
            )
        self._last_frames = frames
        self._composite = IsolatedFrame(
            image.tobytes("raw", "BGRA"),
            width,
            height,
            int(time.monotonic() * 10_000_000),
        )
        return self._composite

    def stop(self) -> None:
        self.closed.set()
        self._last_frames = (None, None)
        self._composite = None
        for index, feed in enumerate(self._feeds):
            self._feeds[index] = None
            if feed is not None:
                feed.stop()
