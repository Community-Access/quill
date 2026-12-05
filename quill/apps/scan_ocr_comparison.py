"""Accessible local OCR comparison and explicit result selection for QUILL Scan."""

from __future__ import annotations

from threading import Event
from typing import Any

import wx

from quill.io.ocr import OcrCancelledError
from quill.io.scanning.document import ScanRecognition
from quill.io.scanning.models import CATALOGUE, model
from quill.io.scanning.recognition import available_engines
from quill.ui.dpi import dip_size

__all__ = ["OcrComparisonDialog", "ScanOcrComparisonMixin"]


class OcrComparisonDialog(wx.Dialog):
    """Read every model's result and choose one—never apply on an OCR side effect."""

    def __init__(
        self,
        parent: Any,
        results: list[ScanRecognition],
        *,
        page_number: int,
    ) -> None:
        import wx

        super().__init__(
            parent,
            title=f"Compare OCR Models — Page {page_number}",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.results = list(results)
        self.action = "close"
        self.selected_result: ScanRecognition | None = None
        root = wx.BoxSizer(wx.VERTICAL)
        intro = wx.StaticText(
            self,
            label=(
                "Local OCR models read the same saved page. Select a result to review its text, "
                "time, confidence and differences. Nothing replaces your corrected text until "
                "you choose Use This Result."
            ),
        )
        intro.Wrap(700)
        root.Add(intro, 0, wx.ALL, 8)
        list_label = wx.StaticText(self, label="&OCR results:")
        self.listbox = wx.ListBox(
            self, choices=[self._row_text(item) for item in self.results], style=wx.LB_SINGLE
        )
        self.listbox.SetName("OCR results")
        self.listbox.SetHelpText(
            "Each result names the OCR model, elapsed time, average confidence and the "
            "number of lines that need review."
        )
        self.listbox.Bind(wx.EVT_LISTBOX, self._show_details)
        root.Add(list_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        root.Add(self.listbox, 1, wx.EXPAND | wx.ALL, 8)
        details_label = wx.StaticText(self, label="De&tails and recognized text:")
        self.details = wx.TextCtrl(self, style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_RICH2)
        self.details.SetName("OCR result details and text")
        self.details.SetHelpText(
            "The selected model's metadata, recognized text and a plain-text difference "
            "from the first successful model."
        )
        root.Add(details_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        root.Add(self.details, 2, wx.EXPAND | wx.ALL, 8)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        copy = wx.Button(self, label="&Copy Result")
        self.ask_ai = wx.Button(self, label="Ask &AI to Compare")
        self.use = wx.Button(self, label="&Use This Result")
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        for button in (copy, self.ask_ai, self.use, close):
            buttons.Add(button, 0, wx.RIGHT, 8)
        copy.SetHelpText("Copy the selected recognized text.")
        self.ask_ai.SetHelpText(
            "Ask the chosen AI to explain disagreements after a separate consent question."
        )
        self.use.SetHelpText(
            "Replace the page's original and corrected OCR with the selected result. "
            "Edited text is protected by another question."
        )
        close.SetHelpText("Close the comparison without changing the page.")
        copy.Bind(wx.EVT_BUTTON, self._copy)
        self.ask_ai.Bind(wx.EVT_BUTTON, self._ask_ai)
        self.use.Bind(wx.EVT_BUTTON, self._use)
        from quill.ui.dialog_contract import apply_modal_ids, bind_close_button

        apply_modal_ids(
            self,
            affirmative_id=wx.ID_CANCEL,
            cancel_id=wx.ID_CANCEL,
            escape_id=wx.ID_CANCEL,
        )
        bind_close_button(self, close, modeless=False)
        close.SetDefault()
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        self.SetSizer(root)
        self.listbox.SetSelection(0 if self.results else wx.NOT_FOUND)
        self._show_details()
        self.SetSize(dip_size(self, 760, 680))
        self.listbox.SetFocus()

    @staticmethod
    def _row_text(item: ScanRecognition) -> str:
        spec = model(item.model_id)
        name = spec.short_name if spec is not None else item.engine or item.model_id
        if item.error:
            return f"{name} — unavailable"
        confidence = item.average_confidence
        quality = (
            f"{confidence:.0f}% average confidence" if confidence is not None else "confidence n/a"
        )
        return f"{name} — {item.elapsed_ms} ms; {quality}; {item.low_confidence_count} review lines"

    def _selected(self) -> ScanRecognition | None:
        index = self.listbox.GetSelection()
        if 0 <= index < len(self.results):
            return self.results[index]
        return None

    def _show_details(self, _event: Any = None) -> None:
        selected = self._selected()
        self.use.Enable(bool(selected is not None and not selected.error and selected.text.strip()))
        self.ask_ai.Enable(sum(not item.error for item in self.results) >= 2)
        if selected is None:
            self.details.SetValue("")
            return
        from quill.io.scanning.comparison import readable_unified_diff

        confidence = selected.average_confidence
        rows = [
            selected.engine or selected.model_id,
            f"Elapsed: {selected.elapsed_ms} milliseconds.",
        ]
        if confidence is not None:
            rows.append(f"Average line confidence: {confidence:.0f} percent.")
        if selected.lines:
            rows.append(f"Lines needing review: {selected.low_confidence_count}.")
        if selected.error:
            rows.extend(["", f"Unavailable: {selected.error}"])
        else:
            rows.extend(["", "Recognized text:", selected.text.rstrip() or "(No text recognized.)"])
            baseline = next((item for item in self.results if not item.error), None)
            if baseline is not None and baseline is not selected:
                rows.extend([
                    "",
                    f"Differences from {baseline.engine or baseline.model_id}:",
                    readable_unified_diff(
                        baseline.text,
                        selected.text,
                        from_name=baseline.engine or baseline.model_id,
                        to_name=selected.engine or selected.model_id,
                    ),
                ])
        self.details.SetValue("\n".join(rows))

    def _copy(self, _event: Any) -> None:
        import wx

        selected = self._selected()
        if selected is None or not selected.text:
            return
        data = wx.TextDataObject(selected.text)
        if not wx.TheClipboard.Open():
            self.details.SetValue(self.details.GetValue() + "\n\nThe clipboard is unavailable.")
            return
        try:
            wx.TheClipboard.SetData(data)
        finally:
            wx.TheClipboard.Close()

    def _ask_ai(self, _event: Any) -> None:
        self.action = "ai"
        self.EndModal(wx.ID_OK)

    def _use(self, _event: Any) -> None:
        self.selected_result = self._selected()
        self.action = "use"
        self.EndModal(wx.ID_OK)


class ScanOcrComparisonMixin:
    """Choose ready engines, run them off-thread and preserve every outcome."""

    def compare_ocr_models(self) -> None:
        import wx

        if self.current is None:
            self.say("Scan or open a page before comparing OCR models.")
            return
        if self.busy:
            return
        ready = set(available_engines(self.ocr))
        choices = [spec for spec in CATALOGUE if spec.id in ready]
        if len(choices) < 2:
            self.say(
                "At least two OCR models must be ready. Open Preferences > OCR Models "
                "to install or set up another engine."
            )
            return
        labels = [f"{spec.short_name} — {spec.tagline}" for spec in choices]
        with wx.MultiChoiceDialog(
            self,
            "Choose two or more local OCR models. They will read the saved page; "
            "the original image is not sent to a service.",
            "Compare OCR Models",
            labels,
        ) as picker:
            recommended = [
                index
                for index, spec in enumerate(choices)
                if spec.recommended or spec.id == self.ocr.engine
            ][:3]
            picker.SetSelections(recommended or [0, 1])
            from quill.ui.dialog_contract import show_modal_dialog

            if show_modal_dialog(picker, "Compare OCR Models") != wx.ID_OK:
                return
            selected = picker.GetSelections()
        if len(selected) < 2:
            self.say("Choose at least two OCR models to compare.")
            return
        chosen = [choices[index].id for index in selected]
        page = self.current
        cancel = Event()
        self.ocr_cancel = cancel
        self.busy = True
        self.say(f"Comparing {len(chosen)} OCR models on the saved page.")

        def work() -> list[ScanRecognition]:
            from quill.io.scanning.comparison import compare_page

            def progress(_done: int, _total: int, message: str) -> None:
                call_after = getattr(wx, "CallAfter", None)
                if callable(call_after):
                    call_after(self.say, message)

            return compare_page(page.image, self.ocr, chosen, cancel, progress=progress)

        def complete(result: Any) -> None:
            self.ocr_cancel = None
            self.busy = False
            if result.exception():
                self.say(
                    "OCR comparison stopped."
                    if isinstance(result.exception(), OcrCancelledError)
                    else "OCR comparison failed."
                )
                return
            rows = result.result()
            page.comparison = rows
            self.unsaved = True
            self.update()
            dialog = OcrComparisonDialog(self, rows, page_number=self.pages.index(page) + 1)
            try:
                from quill.ui.dialog_contract import show_modal_dialog

                answer = show_modal_dialog(dialog, "Compare OCR Models")
            finally:
                action = dialog.action
                chosen_result = dialog.selected_result
                dialog.Destroy()
            if answer != wx.ID_OK:
                self.say("OCR comparison kept with this scan session. Nothing was replaced.")
                return
            if action == "ai":
                self.cmd_scan_ai_compare()
                return
            if action == "use" and chosen_result is not None:
                self._use_ocr_comparison(page, chosen_result)
                return
            self.say("OCR comparison kept with this scan session.")

        self.worker(work, complete)

    def _use_ocr_comparison(self, page: Any, recognition: ScanRecognition) -> None:
        import wx

        if page.edited:
            answer = self._show_message_box(
                "This page contains your corrections. Replace them with the selected OCR "
                "result? The comparison stays saved, but the current text will change.",
                "Use OCR Result",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
            )
            if answer not in (wx.YES, wx.ID_YES):
                self.say("Your corrected text was kept.")
                return
        page.use_comparison_result(recognition)
        self.unsaved = True
        if self.current is page:
            self.editor.ChangeValue(page.corrected)
            self.editor.SetSelection(0, 0)
        name = model(recognition.model_id)
        self.say(f"Using OCR from {name.short_name if name else recognition.engine}.")
