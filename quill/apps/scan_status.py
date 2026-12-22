"""View, Report status (F9): what Scan is doing, which model reads, and Copy Text.

The status used to be a message box: OK and nothing else. It is now a small
window with the same words, followed by which reading model is chosen and which
one produced the current page's text (or that none did, because the page was
judged blank first), and a Copy Text button that puts the current page's
recognized text on the clipboard. The outcome of Copy Text is said through the
window's ``say``, which speaks and brailles (GATE-BRAILLE); nothing here
announces what the screen reader already reads (GATE-13).
"""

import wx

from quill.apps.scan_context import copy_text
from quill.io.scanning.models import engine_label, model
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_modal_dialog
from quill.ui.dpi import dip_size

__all__ = ["ScanStatusDialog", "model_name", "show_status", "status_text"]

TITLE = "QUILL Scan status"


def model_name(engine):
    """A reading model's full name (with its version where the name has one)."""
    found = model(engine)
    return found.name if found is not None else engine_label(engine)


def page_engine_line(page, number, total):
    """Which reading model produced *page*'s text, or why none did."""
    where = f"Page {number} of {total}"
    if page.text_image_stale:
        return f"{where}: text is from a previous image; read this page again."
    if page.reading is not None:
        return f"{where}: read by {model_name(page.reading.model_id)}."
    if "Blank page." in page.notes:
        judged = next((n for n in page.notes if n.startswith("Judged blank by")), "")
        return f"{where}: not read. {judged or 'Judged blank before reading.'}"
    if page.problem:
        return f"{where}: reading failed. {page.problem}"
    if page.corrected.strip() and page.notes:
        return f"{where}: {page.notes[0]}"
    return f"{where}: not read yet."


def status_text(window):
    """The status window's words: the status, then the reading models."""
    rows = [f"Status: {window.status}"]
    rows.append(f"Reading model chosen: {model_name(window.ocr.engine)}.")
    page = window.current
    if page is not None and any(p is page for p in window.pages):
        number = next(i for i, p in enumerate(window.pages, 1) if p is page)
        rows.append(page_engine_line(page, number, len(window.pages)))
    last = getattr(window, "last_blank", None)
    if (
        last is not None
        and last.index is not None
        and not any(p is last.record for p in window.pages)
    ):
        rows.append(
            f"Page {last.number} was skipped as blank by Scan's blank check before "
            f"{engine_label(last.engine)} could read it. Read, Diagnose blank page says why."
        )
    return "\n".join(rows)


class ScanStatusDialog(wx.Dialog):
    def __init__(self, window, text):
        super().__init__(window, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
        self.window = window
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Status:"), 0, wx.LEFT | wx.TOP, 8)
        self.body = wx.TextCtrl(
            self, value=text, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, 520, 180)
        )
        self.body.SetHelpText(
            "What Scan is doing now, which reading model is chosen, and which model read "
            "the current page or why none did."
        )
        root.Add(self.body, 1, wx.EXPAND | wx.ALL, 8)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.copy = wx.Button(self, label="Copy &Text")
        self.copy.SetHelpText("Put the current page's recognized text on the clipboard.")
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Close this window.")
        row.Add(self.copy, 0, wx.RIGHT, 6)
        row.Add(close, 0)
        root.Add(row, 0, wx.ALL, 8)
        self.copy.Bind(wx.EVT_BUTTON, self.on_copy)
        apply_modal_ids(self, affirmative_id=wx.ID_CANCEL, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        self.SetSizerAndFit(root)
        self.body.SetFocus()

    def on_copy(self, _event=None):
        copy_page_text(self.window)


def copy_page_text(window):
    """Copy the current page's recognized text, and say how that went."""
    page = window.current
    text = page.corrected if page is not None else ""
    if not text.strip():
        window.say("This page has no recognized text to copy.")
    elif copy_text(text):
        words = len(text.split())
        window.say(f"Page text copied, {words} word{'s' if words != 1 else ''}.")
    else:
        window.say("Clipboard unavailable.")


def show_status(window):
    dialog = ScanStatusDialog(window, status_text(window))
    try:
        show_modal_dialog(dialog, TITLE)
    finally:
        dialog.Destroy()
