from pathlib import Path

import wx

from quill.apps.scan_checked_rows import select_pages, unchanged_snapshot
from quill.io.scanning.text_export import export_page_images, write_document_export
from quill.ui.dialog_contract import show_message_box, show_modal_dialog

#: Said when an existing destination has not been approved for replacement.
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
    def export_page_images(self):
        if self.busy or not self.pages:
            return
        pages = tuple(self.pages)
        try:
            selected = select_pages(
                self,
                "All pages start selected. Use Space to choose images.",
                "Export page images",
                [f"Page {index}" for index in range(1, len(pages) + 1)],
                defaults=range(len(pages)),
                modal_title="Select pages to export",
                show=show_modal_dialog,
            )
        except ValueError as error:
            self.say(str(error))
            return
        if selected is None:
            return
        if self.busy or not unchanged_snapshot(pages, self.pages):
            self.say("The pages changed. Select pages again.")
            return
        if not selected:
            self.say("No pages selected.")
            return
        with wx.SingleChoiceDialog(
            self,
            "Choose the page-image format.",
            "Export page images",
            ["PNG", "JPEG"],
        ) as formats:
            if show_modal_dialog(formats, "Choose page-image format") != wx.ID_OK:
                return
            kind = "png" if formats.GetSelection() == 0 else "jpeg"
        with wx.DirDialog(self, "Choose the folder for exported page images") as folder:
            if show_modal_dialog(folder, "Choose export folder") != wx.ID_OK:
                return
            target = Path(folder.GetPath())
        if self.busy or not unchanged_snapshot(pages, self.pages):
            self.say("The pages changed. Select pages again.")
            return
        chosen = tuple(pages[index] for index in selected)
        self.busy = True
        self.say(f"Saving {len(chosen)} page images as {kind.upper()}.")

        def complete(result):
            if result.exception():
                self.finish(f"Page images not saved. {save_problem(result.exception())}")
                return
            self.finish(f"Saved {len(result.result())} page images to {target.name}.")

        self.worker(
            lambda: export_page_images(
                target,
                chosen,
                kind=kind,
                original=False,
            ),
            complete,
        )

    def export_document_text(self):
        if self.busy or not self.pages:
            return
        pages = tuple(self.pages)
        try:
            selected = select_pages(
                self,
                "All pages start checked. Space checks or unchecks a page. The file holds your "
                "corrected text and, except in plain text (.txt), the tables you reviewed. "
                "Page boundaries and blank pages are kept. "
                "Scan does not guess headings or other tables.",
                "Export page text",
                [f"Page {i}" for i in range(1, len(pages) + 1)],
                defaults=range(len(pages)),
                modal_title="Select pages to export",
                show=show_modal_dialog,
            )
        except ValueError as error:
            self.say(str(error))
            return
        if selected is None:
            return
        if self.busy or not unchanged_snapshot(pages, self.pages):
            self.say("The pages changed. Select pages again.")
            return
        if not selected:
            self.say("No pages selected.")
            return
        texts = tuple(pages[i].corrected for i in selected)
        tables = tuple(getattr(pages[i], "table_review", None) for i in selected)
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
            "Export page text",
            wildcard=(
                "Text (*.txt)|*.txt|Markdown (*.md)|*.md|HTML (*.html)|*.html|"
                "Word (*.docx)|*.docx|EPUB (*.epub)|*.epub|BRF (*.brf)|*.brf"
            ),
            style=wx.FD_SAVE,
            **self.save_dialog_defaults(".txt"),
        ) as dlg:
            if show_modal_dialog(dlg, "Export page text") != wx.ID_OK:
                return
            target = Path(dlg.GetPath())
            self.remember_folder(target)
        overwrite = False
        if target.exists():
            if (
                show_message_box(
                    f"{target.name} already exists. Replace it?",
                    "Replace export",
                    wx.YES_NO | wx.NO_DEFAULT,
                    self,
                )
                != wx.YES
            ):
                return
            overwrite = True
        if self.busy or not unchanged_snapshot(pages, self.pages):
            self.say("The pages changed. Select pages again.")
            return
        if texts != tuple(pages[i].corrected for i in selected):
            self.say("The page text changed. Select pages again.")
            return
        self.busy = True
        self.say("Saving corrected page text.")

        def complete(result):
            error = result.exception()
            if error:
                message = f"Text not saved. {save_problem(error)}"
            elif target.suffix.casefold() == ".html":
                message = "HTML saved. Review the reading order and document language."
            elif target.suffix.casefold() == ".md":
                message = "Markdown saved. Review the document structure."
            else:
                message = "All text saved."
            self.finish(message)

        page_numbers = tuple(index + 1 for index in selected)
        self.worker(
            lambda: write_document_export(
                target,
                texts,
                page_numbers,
                overwrite=overwrite,
                tables=tables,
                brf_table=self.options.brf_table,
                brf_cells=self.options.brf_cells,
                brf_lines=self.options.brf_lines,
            ),
            complete,
        )
