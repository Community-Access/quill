"""Live picture health for the shared recorder (VIDEO-003, drop.md G6).

:class:`quill.core.picture_health.PictureHealth` judges the frames; this mixin
gives :class:`~quill.platform.windows.screen_recorder.DemoRecorder` one watch
per picture stream, kept across segments so a recovery after a pause is said,
and answers whether the screen is expected to be moving.
"""

from __future__ import annotations

import ctypes
import ctypes.wintypes
from collections.abc import Callable
from typing import Any

from quill.core.picture_health import PictureHealth


class PictureWatch:
    _health: dict[str, PictureHealth]
    _pointer: tuple[int, int] | None
    plan: Any
    on_event: Callable[[str, bool], None]
    mark: Callable[..., float]

    def _watch_picture(self, name: str) -> Callable[[bytes], None]:
        """The frame consumer for one picture stream's health (VIDEO-003)."""
        health = self._health.get(name)
        if health is None:
            # A camera's sensor always moves; a screen is expected to change only
            # while the drawn pointer, or the keyboard focus or text caret, moves
            # inside the recorded area. Most blind presenters never touch the
            # mouse, so the pointer alone would almost never expect motion.
            motion = self._screen_expected_to_move if name == "screen" else None
            health = PictureHealth(name, self._picture_changed, expect_motion=motion)
            self._health[name] = health
        health.restart()
        return health.feed

    def _picture_changed(self, sentence: str, fault: bool) -> None:
        # From the frame reader thread: on_event is the host's thread-safe path.
        self.mark(sentence.rstrip("."))
        self.on_event(sentence, fault)

    def _screen_expected_to_move(self) -> bool:
        # Both are asked every time, so each keeps its own last position.
        pointer = self._pointer_moving()
        keyboard = self._keyboard_moving()
        return pointer or keyboard

    def _keyboard_moving(self) -> bool:
        """True when focus or the caret moved inside the recorded area since last asked."""
        where = _focus_and_caret()
        if where is None:
            return False
        before = getattr(self, "_keyboard", None)
        self._keyboard = where
        if before is None or where == before:
            return False
        left, top, right, bottom = self.plan.bounds
        x, y = where[1]
        return left <= x < right and top <= y < bottom

    def _pointer_moving(self) -> bool:
        """True when the drawn pointer moved inside the recorded area since last asked."""
        if not self.plan.pointer:
            return False
        point = ctypes.wintypes.POINT()
        if not ctypes.windll.user32.GetCursorPos(ctypes.byref(point)):
            return False
        where = (point.x, point.y)
        moved = self._pointer is not None and where != self._pointer
        self._pointer = where
        left, top, right, bottom = self.plan.bounds
        return moved and left <= where[0] < right and top <= where[1] < bottom


class _GuiThreadInfo(ctypes.Structure):
    _fields_ = [  # noqa: RUF012 - the ctypes layout
        ("cbSize", ctypes.wintypes.DWORD),
        ("flags", ctypes.wintypes.DWORD),
        ("hwndActive", ctypes.wintypes.HWND),
        ("hwndFocus", ctypes.wintypes.HWND),
        ("hwndCapture", ctypes.wintypes.HWND),
        ("hwndMenuOwner", ctypes.wintypes.HWND),
        ("hwndMoveSize", ctypes.wintypes.HWND),
        ("hwndCaret", ctypes.wintypes.HWND),
        ("rcCaret", ctypes.wintypes.RECT),
    ]


def _focus_and_caret() -> tuple[int, tuple[int, int]] | None:
    """The focused window and a screen point for the caret (or the focus), or ``None``.

    ``GetGUIThreadInfo`` on the foreground thread: the caret's rectangle, turned
    into screen coordinates, when there is one, else the focused window's top
    left. Any failure is ``None``, which never claims motion.
    """
    try:
        info = _GuiThreadInfo(cbSize=ctypes.sizeof(_GuiThreadInfo))
        user32 = ctypes.windll.user32
        if not user32.GetGUIThreadInfo(0, ctypes.byref(info)):
            return None
        focus = int(info.hwndFocus or 0)
        point = ctypes.wintypes.POINT()
        if info.hwndCaret:
            point.x, point.y = info.rcCaret.left, info.rcCaret.top
            if not user32.ClientToScreen(info.hwndCaret, ctypes.byref(point)):
                return None
        elif focus:
            rect = ctypes.wintypes.RECT()
            if not user32.GetWindowRect(info.hwndFocus, ctypes.byref(rect)):
                return None
            point.x, point.y = rect.left, rect.top
        else:
            return None
        return focus, (point.x, point.y)
    except (AttributeError, OSError):  # not Windows, or no user32
        return None
