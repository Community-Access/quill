"""File > Export as PDF: a searchable PDF or an images-only PDF of the pages.

A listener asked whether Scan exports to PDF. It did, but only one kind, named
"Save as searchable PDF", and that kind needs Tesseract and re-reads every page.
Somebody sending a signed form or a photo exactly as scanned wants the other
kind: the pictures and nothing else. One command now asks which, in a small
window that opens on the kind chosen last time:

* **Searchable PDF**: the page pictures with an invisible text layer, which
  Tesseract reads again for the PDF (so the corrections typed in Scan are not
  in it; Save all text keeps those).
* **Images-only PDF**: the page pictures, one per page, as scanned, with no
  text (``quill.io.scanning.image_pdf``).

A text-only or tagged PDF is not offered: nothing on this computer makes one,
and a promise of accessibility the file would not keep is worse than none.

The card-pair export (Page > Card sides > Export pair as PDF) asks the same
question for its two sides.
"""

from dataclasses import replace
from pathlib import Path
from threading import Event

import wx

from quill.apps.scan_text_export import save_problem
from quill.ui.accessible_group import GroupedRadioBox
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

SEARCHABLE = "searchable"
IMAGES = "images"
#: Kind -> (radio label, file-dialog title, the words in "Saved 3 pages as ...").
KINDS = {
    SEARCHABLE: (
        "Searchable PDF: the page pictures with hidden text read by Tesseract",
        "Export as searchable PDF",
        "a searchable PDF",
    ),
    IMAGES: (
        "Images-only PDF: the page pictures exactly as scanned, with no text",
        "Export as images-only PDF",
        "an images-only PDF",
    ),
}
ORDER = (SEARCHABLE, IMAGES)
NO_TESSERACT = (
    "A searchable PDF needs Tesseract, and it is not installed. "
    "Choose Read, Get Tesseract, or export an images-only PDF instead."
)
EXPLAINED = (
    "A searchable PDF can be searched and read aloud: Tesseract reads each page "
    "again for its hidden text, so the corrections you typed in Scan are not in it. "
    "Save all text keeps those. An images-only PDF holds just the pictures, at their "
    "scanned size and colour, for sending a signed form or a photo as it is; a screen "
    "reader finds no text in it."
)


def saved_sentence(kind, count, name):
    """The one sentence said when the PDF is written."""
    pages = "1 page" if count == 1 else f"{count} pages"
    return f"Saved {pages} as {KINDS[kind][2]}, {name}."


def choose_pdf_kind(parent, kind, count, tesseract):
    """Ask which kind of PDF; the chosen kind, or None when cancelled."""
    with wx.Dialog(parent, title="Export as PDF") as dialog:
        dialog.SetHelpText(
            "Choose what kind of PDF to make from the pages, then press Enter to choose "
            "its name. Escape cancels. " + EXPLAINED
        )
        layout = wx.BoxSizer(wx.VERTICAL)
        heading = wx.StaticText(dialog, label="Export as PDF")
        heading.SetFont(heading.GetFont().Bold())
        layout.Add(heading, 0, wx.ALL, 8)
        pages = "1 page" if count == 1 else f"{count} pages"
        engine = (
            "Local OCR engine: Tesseract. Status: available."
            if tesseract
            else ("Local OCR engine: Tesseract. Status: not installed.")
        )
        intro = wx.StaticText(
            dialog,
            label=f"{pages} will go into the PDF. Choose a PDF kind, then choose file name. "
            f"{engine} {EXPLAINED}",
        )
        intro.Wrap(dialog.FromDIP(440))
        layout.Add(intro, 0, wx.ALL, 8)
        labels = [KINDS[k][0] for k in ORDER]
        if not tesseract:
            labels[0] += " (Tesseract is not installed)"
        kinds = GroupedRadioBox(
            dialog, label="PDF kind", choices=labels, majorDimension=1, style=wx.RA_SPECIFY_COLS
        )
        kinds.SetName("PDF kind")
        kinds.SetHelpText(
            "Searchable PDF: the pictures with hidden text, for searching and reading "
            "aloud; it needs Tesseract. Images-only PDF: just the pictures, as scanned, "
            "with no text. The kind you choose is remembered for next time."
        )
        kinds.SetSelection(ORDER.index(kind) if kind in ORDER else 0)
        layout.Add(kinds, 0, wx.EXPAND | wx.ALL, 8)
        buttons = dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)
        cancel = dialog.FindWindow(wx.ID_CANCEL)
        if cancel is not None:
            cancel.SetLabel("Cancel")
        ok = dialog.FindWindow(wx.ID_OK)
        if ok is not None:
            ok.SetLabel("Save")
            ok.SetName("Save")
            ok.SetDefault()
        layout.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        dialog.SetSizerAndFit(layout)
        kinds.SetFocus()
        if show_modal_dialog(dialog, "Export as PDF") != wx.ID_OK:
            return None
        return ORDER[kinds.GetSelection()]


class ScanPdfExport:
    """The Export as PDF command (File menu, and the card pair's export)."""

    def export_pdf(self, selected=None):
        from quill.io.scanning.models import TESSERACT_ID
        from quill.io.scanning.recognition import engine_available

        if self.busy or not self.pages:
            return
        chosen = tuple(selected or self.pages)
        tesseract = engine_available(self.ocr, TESSERACT_ID)
        remembered = getattr(self.options, "pdf_kind", SEARCHABLE)
        if remembered == SEARCHABLE and not tesseract:
            remembered = IMAGES  # open on the kind that can be made
        kind = choose_pdf_kind(self, remembered, len(chosen), tesseract)
        if kind is None:
            return
        self.remember_pdf_kind(kind)
        if kind == SEARCHABLE and not tesseract:
            self.say(NO_TESSERACT)
            return
        title = KINDS[kind][1]
        with wx.FileDialog(
            self,
            title,
            wildcard="PDF (*.pdf)|*.pdf",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
            **self.save_dialog_defaults(".pdf"),
        ) as dialog:
            if show_modal_dialog(dialog, title) != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
            # Only an existing destination could have prompted for replacement.
            # A new file may appear while the worker is reading pages.
            overwrite = target.exists()
            self.remember_folder(target)
        stop = self.ocr_cancel = Event()
        self.busy = True
        if kind == SEARCHABLE:
            work = self.searchable_work(chosen, target, stop, overwrite)
            self.say("Saving a searchable PDF with Tesseract. Escape cancels.")
        else:
            work = self.images_work(chosen, target, stop, overwrite)
            self.say("Saving an images-only PDF. Escape cancels.")

        def complete(result):
            self.ocr_cancel = None
            error = result.exception()
            self.finish(
                f"PDF not saved: {save_problem(error)}"
                if error
                else saved_sentence(kind, len(chosen), target.name)
            )

        self.worker(work, complete)

    def searchable_work(self, chosen, target, stop, overwrite):
        pages = tuple((p.working_source, p.turns) for p in chosen)
        prefs = self.ocr

        def work():
            # Imported here: choosing a kind needs no PDF library.
            from quill.io.scanning.searchable_pdf import export_pdf

            export_pdf(pages, target, prefs, stop, overwrite=overwrite, title=target.stem)

        return work

    def images_work(self, chosen, target, stop, overwrite):
        from quill.io.scanning.image_pdf import ImagePage

        pages = tuple(
            ImagePage(p.working_source, p.turns, getattr(p.acquired, "dpi", 0) or 0) for p in chosen
        )

        def work():
            from quill.io.scanning.image_pdf import export_image_pdf

            export_image_pdf(pages, target, stop, title=target.stem, overwrite=overwrite)

        return work

    def remember_pdf_kind(self, kind):
        """Keep the kind for next time; a settings file that cannot be written costs nothing."""
        if getattr(self.options, "pdf_kind", None) == kind:
            return
        try:
            self.options = replace(self.options, pdf_kind=kind)
        except TypeError:  # a stand-in window's options without the field
            return
        if getattr(self, "options_path", None) is not None:
            try:
                self.options.save(self.options_path)
            except OSError:
                pass  # the choice still holds until Scan closes
