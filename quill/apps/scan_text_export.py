from pathlib import Path

import wx

from quill.io.scanning.text_export import write_document_text
from quill.ui.dialog_contract import show_message_box, show_modal_dialog


class DocumentTextExport:
    def export_document_text(self):
        if self.busy or not self.pages:
            return
        pages = tuple(self.pages)
        with wx.MultiChoiceDialog(
            self,
            "All pages start selected. Use Space to toggle a page.",
            "Export corrected document text",
            [f"Page {i}" for i in range(1, len(pages) + 1)],
        ) as choices:
            choices.SetSelections(list(range(len(pages))))
            if show_modal_dialog(choices, "Select text pages") != wx.ID_OK:
                return
            selected = sorted(choices.GetSelections())
        if not selected:
            self.say("No pages selected.")
            return
        texts = tuple(pages[i].corrected for i in selected)
        blank = [str(i + 1) for i, text in zip(selected, texts, strict=True) if not text.strip()]
        if (
            blank
            and show_message_box(
                "No usable text on pages " + ", ".join(blank) + ". Keep their empty positions?",
                "Incomplete document text",
                wx.YES_NO | wx.NO_DEFAULT,
                self,
            )
            != wx.YES
        ):
            return
        with wx.FileDialog(
            self,
            "Choose a new UTF-8 text file",
            wildcard="Text (*.txt)|*.txt",
            style=wx.FD_SAVE,
            **self.save_dialog_defaults(".txt"),
        ) as dlg:
            if show_modal_dialog(dlg, "Save corrected document text") != wx.ID_OK:
                return
            target = Path(dlg.GetPath())
            self.remember_folder(target)
        self.busy = True
        self.say("Exporting corrected document text.")

        def complete(result):
            error = result.exception()
            self.finish(
                f"Text export stopped. {error}" if error else "Corrected document text saved."
            )

        self.worker(lambda: write_document_text(target, texts), complete)
