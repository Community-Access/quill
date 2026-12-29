"""A read-only, copyable window that stays open while you work (IW-TXT-2, IW-SR-8).

Quick Insert's **View** (Alt+W) opens an entry here, and Abbreviations >
Statistics opens the report here. Unlike Quick Insert, which closes once it
types, this window is modeless: it stays open when the focus moves to another
program, so the text can be read line by line beside the work it is for.

Viewing the same entry again brings its window forward rather than opening a
second, and an entry closed and opened again comes back **at the line you
left** -- the place is remembered per entry for as long as Inkwell runs
(:class:`ViewerPlaces`).

The text box is read-only and every key the reader uses to read works in it;
Copy All (Alt+C) copies the whole text, and Ctrl+C copies a selection as
usual. Close and Escape close it.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

from quill.ui.dialog_contract import bind_close_button
from quill.ui.dpi import dip_size

__all__ = ["ENTRY_TITLE_PREFIX", "TextViewer", "ViewerPlaces", "show_text"]

#: Every entry viewer's title starts with this, so F1 knows what it is for.
ENTRY_TITLE_PREFIX = "Viewing "


class ViewerPlaces:
    """The open viewers, and the line each key's text was left at."""

    def __init__(self) -> None:
        self.open: dict[str, TextViewer] = {}
        self.lines: dict[str, int] = {}


class TextViewer:
    """One modeless viewer; ``frame`` is the wx.Frame."""

    def __init__(
        self,
        parent: Any,
        title: str,
        text: str,
        *,
        line: int = 0,
        on_closed: Callable[[int], None] | None = None,
    ) -> None:
        self._on_closed = on_closed
        self.frame = wx.Frame(parent, title=title, size=dip_size(parent, 560, 420))
        panel = wx.Panel(self.frame)
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(panel, label="&Text:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.text = wx.TextCtrl(
            panel, value=text, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP
        )
        self.text.SetName(title)
        self.text.SetHelpText(
            "The text, read-only: arrow through it line by line, select and Ctrl+C to "
            "copy part of it. This window stays open while you work in other programs."
        )
        root.Add(self.text, 1, wx.EXPAND | wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        copy = wx.Button(panel, label="&Copy All")
        copy.SetHelpText("Copy the whole text to the clipboard.")
        close = wx.Button(panel, wx.ID_CLOSE, label="Close")
        close.SetHelpText("Close this window. Viewing it again opens it at the same line.")
        row.Add(copy, 0, wx.RIGHT, 6)
        row.AddStretchSpacer(1)
        row.Add(close, 0)
        root.Add(row, 0, wx.EXPAND | wx.ALL, 8)
        panel.SetSizer(root)
        copy.Bind(wx.EVT_BUTTON, lambda _e: self.copy_all())
        bind_close_button(self.frame, close, modeless=True)
        self.frame.Bind(wx.EVT_CHAR_HOOK, self._on_key)
        self.frame.Bind(wx.EVT_CLOSE, self._on_close)
        self.copied = ""
        self.go_to_line(line)

    def show(self) -> None:
        self.frame.Show()
        self.frame.Raise()
        self.text.SetFocus()

    def current_line(self) -> int:
        _ok, _column, line = self.text.PositionToXY(self.text.GetInsertionPoint())
        return max(0, int(line))

    def go_to_line(self, line: int) -> None:
        line = max(0, min(int(line), max(0, self.text.GetNumberOfLines() - 1)))
        position = self.text.XYToPosition(0, line)
        self.text.SetInsertionPoint(position if position >= 0 else 0)
        self.text.ShowPosition(self.text.GetInsertionPoint())

    def copy_all(self) -> bool:
        from quill.ui.say_commands import set_clipboard_text

        copied = bool(set_clipboard_text(self.text.GetValue()))
        self.copied = self.text.GetValue() if copied else ""
        return copied

    def _on_key(self, event: Any) -> None:
        if event.GetKeyCode() == wx.WXK_ESCAPE and not event.HasAnyModifiers():
            self.frame.Close()
            return
        event.Skip()

    def _on_close(self, event: Any) -> None:
        if self._on_closed is not None:
            self._on_closed(self.current_line())
        event.Skip()


def show_text(
    parent: Any,
    places: ViewerPlaces,
    key: str,
    title: str,
    text: str,
) -> TextViewer:
    """Bring *key*'s viewer forward, or open one at the line it was left at."""
    existing = places.open.get(key)
    if existing is not None:
        try:
            if existing.text.GetValue() != text:  # a report worked out again
                line = existing.current_line()
                existing.text.SetValue(text)
                existing.go_to_line(line)
            existing.show()
            return existing
        except RuntimeError:  # its frame was destroyed: open a new one
            places.open.pop(key, None)

    def closed(line: int) -> None:
        places.lines[key] = line
        places.open.pop(key, None)

    viewer = TextViewer(parent, title, text, line=places.lines.get(key, 0), on_closed=closed)
    places.open[key] = viewer
    viewer.show()
    return viewer
