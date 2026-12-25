"""Document Provenance: the one window both editors show for a KNOBE (#4155).

A plain read-only box holding the whole record (``provenance_text``), so a
screen reader or a braille display reviews it line by line, and three things to
do from it. Each closes the window and returns what was chosen; the editor acts
once the window is gone, so focus lands in the document the action opened
instead of behind a dialog.

Nothing here opens a link by itself. A source link is opened only by choosing
it in the list and pressing the button, and only an http or https address is
ever offered (``source_links``).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from quill.core.knobe.reader import PROVENANCE_TITLE
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    set_accessible_name,
    show_modal_dialog,
)
from quill.ui.dpi import dip, dip_size
from quill.ui.read_only_text import reading_field

__all__ = ["ACTION_COPY", "ACTION_LINK", "ACTION_ORIGINAL", "choose_provenance_action"]

ACTION_ORIGINAL = "original"
ACTION_COPY = "copy"
ACTION_LINK = "link"


def choose_provenance_action(
    parent: Any,
    text: str,
    links: Sequence[tuple[str, str]],
    *,
    show: Callable[[Any, str], int] | None = None,
) -> tuple[str, str]:
    """Show the record; return ``(action, url)``, or ``("", "")`` when closed.

    *show* is the host's modal path (QUILL's ``_show_modal_dialog``); without
    one the shared ``show_modal_dialog`` is used, as QUILL Lite's windows do.
    """
    import wx

    dialog = wx.Dialog(
        parent, title=PROVENANCE_TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
    )
    dialog.SetHelpText(
        "What this KNOBE file says about itself and what was checked. Read the record "
        "with the arrow keys."
    )
    gap = dip(dialog, 10)
    root = wx.BoxSizer(wx.VERTICAL)
    root.Add(wx.StaticText(dialog, label="&Record:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
    # Made empty and filled after: a long record handed to the constructor makes
    # wx build a RichEdit, which JAWS shows blank in braille (reading_box, 2026-12).
    record = reading_field(dialog, name="Record")
    record.ChangeValue(text)
    record.SetHelpText(
        "The integrity result first, then what the file declares: contributors, license, "
        "privacy label, limits, history. Read-only. Arrow keys read it line by line."
    )
    root.Add(record, 1, wx.EXPAND | wx.ALL, gap)

    chosen: dict[str, str] = {"action": "", "url": ""}

    def finish(action: str, url: str = "") -> None:
        chosen["action"], chosen["url"] = action, url
        dialog.EndModal(wx.ID_OK)

    link_list = None
    if links:
        root.Add(wx.StaticText(dialog, label="Source &links:"), 0, wx.LEFT | wx.RIGHT, gap)
        link_list = wx.ListBox(dialog, choices=[f"{label}: {url}" for label, url in links])
        set_accessible_name(link_list, "Source links")
        link_list.SetHelpText(
            "Web addresses this file names as its sources. Nothing is opened until you "
            "choose one and press Open Link in Browser."
        )
        link_list.SetSelection(0)
        root.Add(link_list, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)

    row = wx.BoxSizer(wx.HORIZONTAL)
    if link_list is not None:
        open_link = wx.Button(dialog, label="Open Link in &Browser")
        open_link.SetHelpText(
            "Open the chosen source link in your web browser. The address comes from the "
            "file, so check it in the list first."
        )

        def on_link(_event: Any) -> None:
            index = link_list.GetSelection()
            if 0 <= index < len(links):
                finish(ACTION_LINK, links[index][1])

        open_link.Bind(wx.EVT_BUTTON, on_link)
        row.Add(open_link, 0, wx.RIGHT, gap)
    original = wx.Button(dialog, label="View &Original File")
    original.SetHelpText(
        "Open the whole file as a new untitled document, with its frontmatter and its "
        "metadata block exactly as stored. The file itself is not changed."
    )
    original.Bind(wx.EVT_BUTTON, lambda _e: finish(ACTION_ORIGINAL))
    row.Add(original, 0, wx.RIGHT, gap)
    copy = wx.Button(dialog, label="Open Text as &Editable Copy")
    copy.SetHelpText(
        "Open the document text as a new untitled document you can change. The copy has "
        "no KNOBE metadata, so nothing about it is verified."
    )
    copy.Bind(wx.EVT_BUTTON, lambda _e: finish(ACTION_COPY))
    row.Add(copy, 0, wx.RIGHT, gap)
    row.AddStretchSpacer()
    close = wx.Button(dialog, wx.ID_CANCEL, "Close")
    close.SetHelpText("Close this window and go back to the document. Escape does the same.")
    row.Add(close, 0)
    root.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)

    dialog.SetSizerAndFit(root)
    dialog.SetSize(dip_size(dialog, 760, 560))
    apply_modal_ids(dialog, cancel_id=wx.ID_CANCEL, escape_id=wx.ID_CANCEL)
    bind_close_button(dialog, close, modeless=False)
    record.SetFocus()
    record.SetInsertionPoint(0)
    try:
        if show is not None:
            show(dialog, PROVENANCE_TITLE)
        else:
            show_modal_dialog(dialog, PROVENANCE_TITLE)
    finally:
        dialog.Destroy()
    return chosen["action"], chosen["url"]
