from pathlib import Path

import wx

from quill.io.scanning.text_export import write_document_text
from quill.ui.dialog_contract import show_message_box, show_modal_dialog

#: Said when a save dialog chose a file that a new-file-only writer refuses.
EXISTS = "That file already exists. Choose a new name."


def save_problem(error):
    """One plain sentence for why a save failed: never Windows' own "[WinError 183]"."""
    from quill.io.ocr import OcrFailedError, OcrUnavailableError

    if isinstance(error, FileExistsError):
        return EXISTS
    if isinstance(error, PermissionError):
        return "Windows would not let Scan write there. Choose another folder."
    if isinstance(error, OSError):
        return "Scan could not write the file. Check the folder and try again."
    if isinstance(error, (ValueError, OcrFailedError, OcrUnavailableError)):
        return str(error)
    return "Something went wrong while saving."


class DocumentTextExport:
    def send_stream(self):
        from quill.apps.scan_stream import send

        send(self)

    def export_document_text(self):
        if self.busy or not self.pages:
            return
        pages = tuple(self.pages)
        with wx.MultiChoiceDialog(
            self,
            "All pages start selected. Use Space to toggle a page.",
            "Save all text",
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
            "Save all text",
            wildcard="Text (*.txt)|*.txt",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            **self.save_dialog_defaults(".txt"),
        ) as dlg:
            if show_modal_dialog(dlg, "Save all text") != wx.ID_OK:
                return
            target = Path(dlg.GetPath())
            self.remember_folder(target)
        self.busy = True
        self.say("Saving all text.")

        def complete(result):
            error = result.exception()
            self.finish(f"Text not saved. {save_problem(error)}" if error else "All text saved.")

        self.worker(lambda: write_document_text(target, texts, overwrite=True), complete)
