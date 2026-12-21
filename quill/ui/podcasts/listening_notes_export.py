"""Export selected listening notes to a QUILL or Lite document."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import wx

from quill.core.listening_notes import ListeningNote, render_html, render_markdown
from quill.core.storage import write_text_atomic
from quill.ui.dialog_contract import show_modal_dialog


def export_listening_notes(host: object, notes: Iterable[ListeningNote]) -> bool:
    dialog = wx.FileDialog(
        getattr(host, "frame", None),
        "Export Listening Notes",
        defaultFile="Listening Notes.md",
        wildcard="Markdown (*.md)|*.md|Accessible HTML (*.html)|*.html",
        style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
    )
    try:
        if show_modal_dialog(dialog, "Export Listening Notes") != wx.ID_OK:
            return False
        path = Path(dialog.GetPath())
    finally:
        dialog.Destroy()
    extension = path.suffix.lower()
    if extension not in {".md", ".html", ".htm"}:
        path = path.with_suffix(".md")
        extension = ".md"
    text = (
        render_html(tuple(notes))
        if extension in {".html", ".htm"}
        else render_markdown(tuple(notes))
    )
    try:
        write_text_atomic(path, text)
    except OSError as error:
        host._announce(f"Could not export listening notes: {error}")
        return False
    host._announce(f"Listening notes exported to {path}.")
    return True
