"""A picture on screen for anyone who can see it: a page, a made picture, a camera's view.

QUILL Scan and the Picture Maker were built screen reader first, and for a
while they drew no picture at all: a sighted helper looking over a blind
user's shoulder saw a list and some text, never the page that was scanned or
the card that was made (2026-12-08). This panel is that picture.

It is never focusable and says nothing. A screen reader user already hears
everything the picture holds through the window's own words (the recognized
text, the AI check, the camera guidance), so a stop in the Tab order with
nothing to say would only be a cost. It scales the picture to fit, keeps its
shape, follows the system colours around it, and reloads a file only when the
file, or the way it is turned, has changed: the main window asks on every
keystroke.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import wx

from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name


class PicturePreview(wx.Panel):
    def __init__(self, parent: wx.Window, name: str, size: tuple[int, int]) -> None:
        super().__init__(parent, name=name, style=wx.BORDER_THEME)
        self.SetMinSize(dip_size(parent, *size))
        set_spoken_name(self, name)  # heard only when exploring by object navigation
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.image: wx.Image | None = None
        self.key: tuple[str, int, float] | None = None
        self._drawn: tuple[Any, wx.Bitmap] | None = None  # scaled once per picture and size
        self.Bind(wx.EVT_PAINT, self._on_paint)
        self.Bind(wx.EVT_SIZE, self._on_size)

    def AcceptsFocus(self) -> bool:  # noqa: N802 - wx's name
        return False

    def AcceptsFocusFromKeyboard(self) -> bool:  # noqa: N802  # A11Y-TAB-1-OK: a picture with no children, never a tab stop
        return False

    def show_file(self, path: Path | str | None, turns: int = 0) -> None:
        """Show the picture at *path*, turned *turns* quarter-turns clockwise."""
        if not path:
            self.clear()
            return
        path = Path(path)
        try:
            key = (str(path), turns % 4, path.stat().st_mtime)
        except OSError:
            self.clear()
            return
        if key == self.key:
            return
        with wx.LogNull():  # a file wx cannot read shows nothing, not a message box
            image = wx.Image(str(path))
        if not image.IsOk():
            self.clear()
            return
        for _ in range(turns % 4):
            image = image.Rotate90(True)
        self.image, self.key = image, key
        self.Refresh()

    def show_bytes(self, data: bytes | None) -> None:
        """Show a picture held in memory (PNG, JPEG...), such as Converter's frames."""
        if not data:
            self.clear()
            return
        key = ("bytes", len(data), float(hash(data)))
        if key == self.key:
            return
        with wx.LogNull():
            image = wx.Image(io.BytesIO(data))
        if not image.IsOk():
            self.clear()
            return
        self.image, self.key = image, key
        self.Refresh()

    def show_frame(self, frame: Any) -> None:
        """Show a camera frame: an OpenCV BGR array, any size."""
        if frame is None:
            return
        if frame.ndim == 2:  # a grey camera
            frame = frame[:, :, None].repeat(3, axis=2)
        height, width = frame.shape[:2]
        rgb = frame[:, :, 2::-1].copy()  # BGR (or BGRA) to RGB, and contiguous for wx
        self.image, self.key = wx.Image(width, height, rgb.tobytes()), None
        self.Refresh()

    def clear(self) -> None:
        if self.image is not None:
            self.image, self.key = None, None
            self.Refresh()

    def fitted(self) -> tuple[int, int, int, int] | None:
        """Where the picture is drawn, (x, y, width, height), or None with no picture."""
        if self.image is None:
            return None
        room_w, room_h = self.GetClientSize()
        w, h = self.image.GetWidth(), self.image.GetHeight()
        if room_w < 2 or room_h < 2 or w < 1 or h < 1:
            return None
        scale = min(room_w / w, room_h / h)
        fit_w, fit_h = max(1, int(w * scale)), max(1, int(h * scale))
        return (room_w - fit_w) // 2, (room_h - fit_h) // 2, fit_w, fit_h

    def _on_size(self, event: wx.SizeEvent) -> None:
        self.Refresh()
        event.Skip()

    def _on_paint(self, _event: wx.PaintEvent) -> None:
        dc = wx.AutoBufferedPaintDC(self)
        dc.SetBackground(wx.Brush(self.GetBackgroundColour()))
        dc.Clear()
        where = self.fitted()
        if where is None or self.image is None:
            return
        x, y, w, h = where
        # A camera frame (no key) is new every time: scaled quickly. A page is
        # scaled well once for each size, not on every paint while resizing.
        if self.key is None:
            bitmap = wx.Bitmap(self.image.Scale(w, h, wx.IMAGE_QUALITY_NORMAL))
        else:
            if self._drawn is None or self._drawn[0] != (self.key, w, h):
                self._drawn = (
                    (self.key, w, h),
                    wx.Bitmap(self.image.Scale(w, h, wx.IMAGE_QUALITY_HIGH)),
                )
            bitmap = self._drawn[1]
        dc.DrawBitmap(bitmap, x, y)
