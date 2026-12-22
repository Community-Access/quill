"""Compare local OCR models on one page, and export every page with all its text.

Comparing never changes the page by itself: each ready model reads the same
working image, the results are kept with the page, and the text changes only
when the person takes a line with Use This Line or chooses Use This Result.
Everything here runs on this computer.
"""

from dataclasses import replace
from pathlib import Path
from threading import Event

import wx

from quill.apps.scan_context import copy_text
from quill.io.ocr import OcrCancelledError
from quill.io.scanning.comparison import (
    compare_page,
    difference_sentence,
    differing_lines,
    readable_unified_diff,
    take_line,
)
from quill.io.scanning.export import export_all_pages
from quill.io.scanning.models import CATALOGUE, engine_label, plain_label
from quill.io.scanning.recognition import available_engines
from quill.ui.dialog_contract import (
    apply_modal_ids,
    bind_close_button,
    show_message_box,
    show_modal_dialog,
)
from quill.ui.dpi import dip_size

TITLE = "Compare OCR models"


def row_text(item):
    name = engine_label(item.model_id)
    if item.error:
        return f"{name}: not available"
    confidence = item.average_confidence
    quality = "no confidence reported" if confidence is None else f"{confidence:.0f} percent"
    return f"{name}: {item.elapsed_ms} ms, {quality}, {item.low_confidence_count} lines to review"


def detail_text(item, results):
    rows = [item.engine or item.model_id, f"Time: {item.elapsed_ms} milliseconds."]
    confidence = item.average_confidence
    if confidence is not None:
        rows.append(f"Average line confidence: {confidence:.0f} percent.")
    if item.lines:
        rows.append(f"Lines to review: {item.low_confidence_count}.")
    if item.error:
        return "\n".join([*rows, "", f"Not available: {item.error}"])
    rows.extend(["", "Recognized text:", item.text.rstrip() or "(No text recognized.)"])
    baseline = next((other for other in results if not other.error), None)
    if baseline is not None and baseline is not item:
        names = baseline.engine or baseline.model_id, item.engine or item.model_id
        rows.extend([
            "",
            f"Differences from {names[0]}:",
            readable_unified_diff(baseline.text, item.text, from_name=names[0], to_name=names[1]),
        ])
    return "\n".join(rows)


class OcrComparisonDialog(wx.Dialog):
    """Read each model's result. Nothing is applied unless Use This Result is chosen."""

    def __init__(self, parent, results, page_number, ask_ai=False, page_text=None):
        super().__init__(
            parent,
            title=f"{TITLE}, page {page_number}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.results = list(results)
        self.chosen = None
        self.wants_ai = False
        # The page's own text, which Use This Line changes one line at a time;
        # None when the caller offers no line-by-line choice.
        self.page_text = page_text
        self.pairs = []
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(self, label=difference_sentence(self.results))
        root.Add(intro, 0, wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&OCR results:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.rows = wx.ListBox(self, choices=[row_text(item) for item in self.results])
        self.rows.SetName("OCR results")
        self.rows.SetHelpText(
            "One row for each OCR model: its time, average confidence and the number of "
            "lines to review. Arrow to a row to read its text in Details."
        )
        root.Add(self.rows, 1, wx.EXPAND | wx.ALL, 8)
        label = wx.StaticText(self, label="De&tails and recognized text:")
        root.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self.details = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY)
        self.details.SetName("Details and recognized text")
        self.details.SetHelpText(
            "The selected model's text, and its line differences from the first model "
            "that produced a result. Lines starting with minus are the first model's; "
            "lines starting with plus are this model's."
        )
        root.Add(self.details, 2, wx.EXPAND | wx.ALL, 8)
        self.lines = self.take = None
        if page_text is not None:
            label = wx.StaticText(self, label="&Lines that differ from your page:")
            root.Add(label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
            self.lines = wx.ListBox(self)
            self.lines.SetName("Lines that differ from your page")
            self.lines.SetHelpText(
                "Each line where the selected model read your page differently: your "
                "line, then the model's. Press Enter, or choose Use This Line, to take "
                "the model's line into your page; the rest of your text is unchanged."
            )
            # Enter is caught at the dialog, before the list: a screen reader
            # can swallow a list box's own key-down (EVT_CHAR_HOOK fires first).
            self.Bind(wx.EVT_CHAR_HOOK, self.line_key)
            root.Add(self.lines, 1, wx.EXPAND | wx.ALL, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        copy = wx.Button(self, label="&Copy Result")
        copy.SetHelpText("Copy the selected model's recognized text to the clipboard.")
        self.use = wx.Button(self, label="&Use This Result")
        self.use.SetHelpText(
            "Replace this page's OCR and text with the selected result. If you have "
            "corrected the page, or taken lines with Use This Line, QUILL Scan asks "
            "before replacing them."
        )
        row = [copy, self.use]
        if self.lines is not None:
            self.take = wx.Button(self, label="Use This Li&ne")
            self.take.SetHelpText(
                "Put the selected model's reading of the selected line into your page, "
                "in place of your line. Other lines are not changed."
            )
            self.take.Bind(wx.EVT_BUTTON, self.use_line)
            row.append(self.take)
        if ask_ai:
            explain = wx.Button(self, label="Ask &AI About These Results...")
            explain.SetHelpText(
                "Close this dialog and ask the AI you chose to explain the differences. "
                "A question first says what text is sent and who receives it. The page "
                "image is never sent and your text is not changed."
            )
            explain.Bind(wx.EVT_BUTTON, self.ask_ai)
            row.append(explain)
        # Created last, so Tab reaches it last, as the row reads.
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText(
            "Close. Lines you took with Use This Line stay in your page; nothing else "
            "changes. The comparison stays with the page."
        )
        for button in (*row, close):
            buttons.Add(button, 0, wx.RIGHT, 8)
        root.Add(buttons, 0, wx.ALL, 8)
        self.rows.Bind(wx.EVT_LISTBOX, self.show)
        copy.Bind(wx.EVT_BUTTON, self.copy)
        self.use.Bind(wx.EVT_BUTTON, self.accept)
        apply_modal_ids(self, affirmative_id=wx.ID_CANCEL, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)
        self.SetSizer(root)
        self.SetSize(dip_size(self, 760, 640))
        if self.results:
            self.rows.SetSelection(0)
        self.show()
        self.rows.SetFocus()

    def selected(self):
        index = self.rows.GetSelection()
        return self.results[index] if 0 <= index < len(self.results) else None

    def show(self, _event=None):
        item = self.selected()
        self.use.Enable(item is not None and not item.error and bool(item.text.strip()))
        self.details.SetValue("" if item is None else detail_text(item, self.results))
        self.show_lines()

    def show_lines(self):
        if self.lines is None:
            return
        item = self.selected()
        usable = item is not None and not item.error and bool(item.text.strip())
        self.pairs = differing_lines(self.page_text, item.text) if usable else []
        name = engine_label(item.model_id) if item is not None else ""
        self.lines.Set([
            f"Line {number}. Yours: {mine.replace(chr(10), ' ')}. {name}: {theirs}."
            for number, mine, theirs in self.pairs
        ])
        if self.pairs:
            self.lines.SetSelection(0)
        self.take.Enable(bool(self.pairs))

    def line_key(self, event):
        in_lines = self.lines is not None and wx.Window.FindFocus() is self.lines
        if in_lines and event.GetKeyCode() in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.use_line()
        else:
            event.Skip()

    def use_line(self, _event=None):
        index = self.lines.GetSelection()
        item = self.selected()
        if not 0 <= index < len(self.pairs) or item is None:
            return
        number, mine, theirs = self.pairs[index]
        try:
            self.page_text = take_line(self.page_text, number, mine, theirs)
        except ValueError as problem:
            self.GetParent().say(str(problem))
            return
        self.show_lines()
        if self.pairs:
            self.lines.SetSelection(min(index, len(self.pairs) - 1))
        self.GetParent().say(f"Line {number} now uses {engine_label(item.model_id)}'s reading.")

    def copy(self, _event):
        item = self.selected()
        parent = self.GetParent()
        if item is None or not item.text:
            parent.say("No recognized text to copy.")
        elif copy_text(item.text):
            parent.say("Result copied.")
        else:
            parent.say("Clipboard unavailable.")

    def accept(self, _event):
        self.chosen = self.selected()
        self.EndModal(wx.ID_OK)

    def ask_ai(self, _event):
        self.wants_ai = True
        self.EndModal(wx.ID_CANCEL)


class OcrComparison:
    def compare_commands(self):
        return [("compare", "Compare OCR &models on this page...", self.compare_ocr_models)]

    def all_pages_commands(self):
        return [("all_pages", "Save a&ll pages and text...", self.save_all_pages)]

    def compare_states(self):
        return {
            "compare": self.current is not None and not self.busy,
            "all_pages": bool(self.pages) and not self.busy,
        }

    def compare_ocr_models(self):
        page = self.current
        if page is None or self.busy:
            return
        ready = set(available_engines(self.ocr))
        choices = [spec for spec in CATALOGUE if spec.id in ready]
        if len(choices) < 2:
            self.say(
                "Only one OCR model is ready. Open Read, Reading models and settings to set up "
                "another, then compare."
            )
            return
        with wx.MultiChoiceDialog(
            self,
            "Choose two or more OCR models. Each reads this page on this computer; "
            "nothing is uploaded and your text is not changed.",
            TITLE,
            [plain_label(spec.id) for spec in choices],
        ) as picker:
            picker.SetSelections(list(range(len(choices))))
            if show_modal_dialog(picker, TITLE) != wx.ID_OK:
                return
            chosen = [choices[index].id for index in picker.GetSelections()]
        if len(chosen) < 2:
            self.say("Choose at least two OCR models to compare.")
            return
        self.busy = True
        stop = self.ocr_cancel = Event()
        prefs, turns = self.ocr, page.turns
        image_snapshot = replace(page)
        number = next(i for i, p in enumerate(self.pages, 1) if p is page)
        self.say(f"Comparing {len(chosen)} OCR models on page {number}. Escape cancels.")

        def read(model_id):
            return self.read_working_page(page, turns, replace(prefs, engine=model_id), stop)

        def compared(result):
            if self.ocr_cancel is not stop:
                return
            self.ocr_cancel = None
            gone = (
                not any(p is page for p in self.pages)
                or turns != page.turns
                or page.working_source != image_snapshot.working_source
                or page.geometry != image_snapshot.geometry
            )
            if stop.is_set() or gone or isinstance(result.exception(), OcrCancelledError):
                self.finish("OCR comparison cancelled. Text retained.")
                return
            if result.exception():
                self.finish("OCR comparison failed. Text retained.")
                return
            attempts, geometry = result.result()
            page.comparison = [replace(attempt, geometry=geometry) for attempt in attempts]
            self.unsaved = True
            self.finish(f"OCR comparison ready. {difference_sentence(page.comparison)}")
            self.review_comparison(page, number)

        def progress(message):
            wx.CallAfter(self.say, message)

        def compare():
            from quill.io.scanning.geometry import working_geometry

            geometry = working_geometry(image_snapshot, turns)
            attempts = compare_page(read, chosen, stop, progress=progress)
            if geometry is not None and working_geometry(image_snapshot, turns) != geometry:
                raise ValueError("Page image changed during comparison.")
            return attempts, geometry

        self.worker(compare, compared)

    def review_comparison(self, page, number):
        # Where the window has the AI menu, the dialog offers its comparison command.
        explain = getattr(self, "compare_with_ai", None)
        dialog = OcrComparisonDialog(
            self, page.comparison, number, ask_ai=callable(explain), page_text=page.corrected
        )
        try:
            accepted = show_modal_dialog(dialog, TITLE) == wx.ID_OK
            attempt, wants_ai = dialog.chosen, dialog.wants_ai
            lined = dialog.page_text
        finally:
            dialog.Destroy()
        # Lines taken with Use This Line are choices the person made one by one,
        # so they go into the page first, however the dialog closed. Use This
        # Result then meets them as corrections and asks before replacing them,
        # rather than dropping them without a word, which is what it did.
        took_lines = lined is not None and lined != page.corrected
        if took_lines:
            page.corrected, page.edited = lined, True
            self.unsaved = True
            if self.current is page:
                self.editor.ChangeValue(page.corrected)
                self.editor.SetSelection(0, 0)
            if not accepted:
                self.say("The lines you chose are in your page.")
        if wants_ai:
            explain(page)
            return
        if not accepted or attempt is None or attempt.error:
            if not took_lines:
                self.say("Nothing replaced. The comparison stays with this page.")
            return
        question = (
            "You took lines into this page with Use This Line. Use This Result replaces "
            "the whole page, those lines too. Replace it with the selected OCR result?"
            if took_lines
            else "This page has your corrections. Replace them with the selected OCR result?"
        )
        if (
            page.edited
            and show_message_box(
                question, "Use OCR result", wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, self
            )
            != wx.YES
        ):
            self.say(
                "Your text was kept, with the lines you chose."
                if took_lines
                else "Your corrected text was kept."
            )
            return
        page.use_attempt(attempt)
        self.unsaved = True
        if self.current is page:
            self.editor.ChangeValue(page.corrected)
            self.editor.SetSelection(0, 0)
        self.say(f"Page {number} now uses the text from {engine_label(attempt.model_id)}.")

    def save_all_pages(self):
        if self.busy or not self.pages:
            return
        with wx.FileDialog(
            self,
            "Save all pages and text",
            defaultFile="QUILL Scan pages.zip",
            wildcard="ZIP archive (*.zip)|*.zip",
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dialog:
            if show_modal_dialog(dialog, "Save all pages and text") != wx.ID_OK:
                return
            target = Path(dialog.GetPath())
        pages = [replace(page) for page in self.pages]
        self.busy = True
        self.say(f"Saving {len(pages)} pages with their images and text.")

        def saved(result):
            issue = result.exception()
            if issue:
                self.finish(f"All-pages export failed. {issue}")
            else:
                self.finish(f"Saved {len(pages)} pages, images and text to {target.name}.")

        self.worker(lambda: export_all_pages(target, pages), saved)
