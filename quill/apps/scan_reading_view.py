"""QUILL Scan's reading area: the page's heading, its text and its picture.

The recognized text was squeezed into four fifths of a row beside a picture
the size of a stamp, in the default small font hard against the box's edge --
for anyone who can see the screen, a page you had to lean in to read. The
reading area is now:

* a **heading** for the page -- "Page 2 of 5" in large type, and under it what
  is known about it: which reader read it, how many lines are worth checking,
  two columns, a twin of the page before, edited;
* the **text** in a comfortable reading size with room around it;
* the **picture** beside it on its own mat, as large as the window allows, with
  a divider between the two that can be dragged.

Nothing here speaks. The heading says only what Scan already said aloud when
the page arrived (GATE-13: the screen reader is not told twice), so it is for
eyes; the screen reader still meets the controls it always did, in the same
order -- scanners, pages, recognized text -- and the picture is still never a
tab stop. Every colour is the system's, so High Contrast and dark themes are
followed rather than fought.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import wx

from quill.ui.dpi import dip
from quill.ui.picture_preview import PicturePreview

__all__ = ["NO_PAGES_TEXT", "ScanReadingView", "page_heading"]

#: The text box's type size, against the system's own.
TEXT_SCALE = 1.35
#: The heading's type size, against the system's own.
HEADING_SCALE = 1.6
#: Where the divider starts: the text's share of the width.
TEXT_SHARE = 0.58
#: The text box's own words while there is no page. The heading says the same
#: for eyes; this is what the screen reader reads when Tab reaches the box,
#: instead of a blank read-only box. It is never a page's text: saving, copying
#: and exporting all read the pages, never this box.
NO_PAGES_TEXT = "No pages yet. Scan a page with F5, or add pictures from the Batch menu."


def page_heading(pages: Sequence[Any], current: Any) -> tuple[str, str]:
    """(title, detail) for the page shown: pure, so it is tested without a window."""
    if current is None or not pages:
        return ("No pages yet", "Scan a page with F5, or add pictures from the Batch menu.")
    number = next((i for i, page in enumerate(pages, 1) if page is current), 0)
    title = f"Page {number} of {len(pages)}" if number else "Page"
    facts: list[str] = []
    reading = getattr(current, "reading", None)
    if reading is not None and getattr(reading, "engine", ""):
        facts.append(f"Read by {reading.engine}")
    elif not getattr(current, "attempted", False):
        facts.append("Not read yet")
    doubtful = getattr(reading, "low_confidence_count", 0) if reading is not None else 0
    if doubtful:
        facts.append(f"{doubtful} line{'s' if doubtful != 1 else ''} worth checking")
    facts.extend(note.rstrip(".") for note in getattr(current, "notes", ()) if note)
    if getattr(current, "edited", False):
        facts.append("Edited")
    return (title, " · ".join(facts))


class ScanReadingView:
    """Builds the reading area into Scan's main panel; ``update_heading`` refreshes it."""

    def build_reading_view(self, panel: wx.Window, layout: wx.Sizer) -> None:
        self.reading_split = wx.SplitterWindow(
            panel, style=wx.SP_LIVE_UPDATE | wx.SP_THIN_SASH | wx.SP_NOBORDER
        )
        split = self.reading_split
        split.SetMinimumPaneSize(dip(panel, 220))
        split.SetSashGravity(TEXT_SHARE)  # the text keeps its share as the window grows

        text_side = wx.Panel(split)
        column = wx.BoxSizer(wx.VERTICAL)
        self.heading_title = wx.StaticText(text_side, label="")
        self.heading_title.SetFont(_scaled(self.heading_title, HEADING_SCALE, bold=True))
        self.heading_detail = wx.StaticText(text_side, label="")
        self.heading_detail.SetForegroundColour(wx.SystemSettings.GetColour(wx.SYS_COLOUR_GRAYTEXT))
        column.Add(self.heading_title, 0, wx.LEFT | wx.RIGHT | wx.TOP, dip(panel, 8))
        column.Add(self.heading_detail, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, dip(panel, 8))
        # The label stays right before the box it names, as before.
        column.Add(wx.StaticText(text_side, label="Recognized &text"), 0, wx.LEFT, dip(panel, 8))
        self.editor = wx.TextCtrl(text_side, style=wx.TE_MULTILINE, name="Recognized text")
        self.editor.SetEditable(False)
        self.editor.SetHelpText(
            "Read or edit with standard text keys. Control+S saves this page's text. "
            "Online OCR proposals require review before replacing edits."
        )
        self.editor.SetFont(_scaled(self.editor, TEXT_SCALE))
        self.editor.SetMargins(dip(panel, 14), dip(panel, 10))
        column.Add(self.editor, 1, wx.EXPAND | wx.ALL, dip(panel, 6))
        text_side.SetSizer(column)

        picture_side = wx.Panel(split)
        mat = wx.SystemSettings.GetColour(wx.SYS_COLOUR_APPWORKSPACE)
        picture_side.SetBackgroundColour(mat)
        stack = wx.BoxSizer(wx.VERTICAL)
        caption = wx.StaticText(picture_side, label="Page picture")
        caption.SetForegroundColour(wx.SystemSettings.GetColour(wx.SYS_COLOUR_GRAYTEXT))
        stack.Add(caption, 0, wx.ALL, dip(panel, 8))
        self.preview = PicturePreview(picture_side, "Page picture", (280, 360))
        self.preview.SetHelpText("The current page as scanned, for anyone who can see the screen.")
        self.preview.SetBackgroundColour(mat)
        stack.Add(self.preview, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, dip(panel, 12))
        picture_side.SetSizer(stack)

        split.SplitVertically(text_side, picture_side)
        split.Bind(wx.EVT_SIZE, self._place_divider_once)
        layout.Add(split, 1, wx.EXPAND | wx.ALL, 5)
        self.update_heading()

    def _place_divider_once(self, event: wx.SizeEvent) -> None:
        """Put the divider at the text's share the first time there is a width."""
        event.Skip()
        width = event.GetSize().GetWidth()
        if width > 2 * self.reading_split.GetMinimumPaneSize():
            self.reading_split.Unbind(wx.EVT_SIZE, handler=self._place_divider_once)
            wx.CallAfter(self.reading_split.SetSashPosition, int(width * TEXT_SHARE))

    def update_heading(self) -> None:
        """Show the current page's heading. Visual only: it is never announced."""
        self.show_no_pages_text()
        title, detail = page_heading(self.pages, self.current)
        if self.heading_title.GetLabel() != title:
            self.heading_title.SetLabel(title)
        if self.heading_detail.GetLabel() != detail:
            self.heading_detail.SetLabel(detail)
            self.heading_detail.Wrap(max(dip(self.heading_detail, 240), self.editor.GetSize()[0]))
        self.heading_title.GetParent().Layout()

    def show_no_pages_text(self) -> None:
        """Before any page, the text box says how to get one; a page replaces it.

        ``ChangeValue`` fires no text event, so this is never taken for an edit.
        Whatever puts a page's text in the box (``select_page``) replaces it.
        """
        editor = self.editor
        if self.current is None:
            if editor.GetValue() != NO_PAGES_TEXT:
                editor.ChangeValue(NO_PAGES_TEXT)
            editor.SetEditable(False)
        elif editor.GetValue() == NO_PAGES_TEXT and self.current.corrected != NO_PAGES_TEXT:
            editor.ChangeValue(self.current.corrected)


def _scaled(window: wx.Window, scale: float, *, bold: bool = False) -> wx.Font:
    """The system's own font at *scale*, so a user's chosen size still leads."""
    font = wx.SystemSettings.GetFont(wx.SYS_DEFAULT_GUI_FONT)
    font.SetFractionalPointSize(max(font.GetFractionalPointSize() * scale, 11.0))
    if bold:
        font.MakeBold()
    return font
