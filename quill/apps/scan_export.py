"""Save every scanned image and text rendition as one portable archive."""

from __future__ import annotations

from functools import partial
from pathlib import Path
from typing import Any

__all__ = ["ScanExportMixin"]


class ScanExportMixin:
    def save_all_pages_and_text(self) -> None:
        import wx

        if not self.pages:
            self.say("Scan or open at least one page before exporting all pages.")
            return
        if self.busy:
            return
        with wx.FileDialog(
            self,
            "Save all pages and text",
            defaultFile="QUILL Scan pages.zip",
            wildcard="QUILL Scan export (*.zip)|*.zip",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            from quill.ui.dialog_contract import show_modal_dialog

            if show_modal_dialog(dialog, "Save all pages and text") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        pages = list(self.pages)
        self.busy = True
        self.say(f"Saving {len(pages)} page(s), every image and all recognized text.")

        from quill.io.scanning.export import export_all_pages

        task = partial(export_all_pages, target, pages)

        def complete(result: Any) -> None:
            self.busy = False
            if result.exception():
                self.say(f"All-pages export failed. {result.exception()}")
                return
            self.say(f"Saved all {len(pages)} page(s), images and text to {target.name}.")

        self.worker(task, complete)
