"""Native learning chooser: explicit preset review and optional local sample playback."""

from __future__ import annotations

from collections.abc import Callable

import wx
from wx.lib.scrolledpanel import ScrolledPanel

from quill.core.ai.agent_learning_chooser import (
    CardReview,
    LearningCapabilities,
    LearningChooser,
    LearningResult,
    accept_review,
    chooser_for,
    illustrative_sample,
    skip_first_run,
)
from quill.core.ai.agent_learning_preview import (
    PreviewState,
    SamplePreview,
    available_agent_preview,
)
from quill.core.ai.agent_looks import LookId, PreferenceField
from quill.core.transcription_settings import EditorDictationSettings
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip, dip_size
from quill.ui.read_only_text import add_reading_field, reading_field, size_window_for_reading


class AgentLearningDialog(wx.Dialog):
    def __init__(
        self,
        parent: wx.Window,
        model: LearningChooser,
        *,
        first_run: bool,
        announce: Callable[[str], None],
        preview: SamplePreview | None,
        current_context: Callable[[], bool] = lambda: True,
    ) -> None:
        super().__init__(
            parent,
            title="Choose how you work with an AI agent",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self._model = model
        self._announce = announce
        self._preview = preview
        self._current_context = current_context
        self._preview_timer = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, self._check_preview_context, self._preview_timer)
        self._generation = 0
        self._closed = False
        self._review: CardReview | None = None
        self.change_checks: list[wx.CheckBox] = []
        self.SetHelpText(
            "Review a preset and check only the settings to apply. No sample plays automatically."
        )
        root = wx.BoxSizer(wx.VERTICAL)
        pad = dip(self, 5)
        root.Add(wx.StaticText(self, label="Learning presets"), 0, wx.LEFT | wx.TOP, pad)
        self.cards = wx.ListBox(
            self,
            choices=[
                row.preset.label
                + (" — unavailable: " + row.unavailable_reason if not row.enabled else "")
                for row in model.cards
            ],
            size=dip_size(self, 500, 125),
            style=wx.LB_SINGLE,
        )
        set_accessible_name(self.cards, "Learning presets")
        self.cards.SetHelpText("Arrow through the presets. Unavailable cards cannot be applied.")
        root.Add(self.cards, 1, wx.ALL | wx.EXPAND, pad)
        self.description = reading_field(
            self, name="Description and illustrative sample", min_lines=5, min_chars=65
        )
        self.description.SetHelpText("Read the sample and capability information. Nothing is sent.")
        add_reading_field(root, self.description, border=pad)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self.play = wx.Button(self, label="&Play sample")
        self.play.SetHelpText(
            "Hear this illustrative sample with an installed local voice, "
            "or request a screen-reader announcement."
        )
        self.stop = wx.Button(self, label="S&top sample")
        self.stop.SetHelpText("Stop only this sample preview.")
        row.Add(self.play, 0, wx.ALL, pad)
        row.Add(self.stop, 0, wx.ALL, pad)
        root.Add(row, 0, wx.EXPAND)
        self.preview_status = wx.StaticText(self, label="No preview is playing.")
        root.Add(self.preview_status, 0, wx.ALL, pad)
        self.check_panel = ScrolledPanel(self, style=wx.TAB_TRAVERSAL)
        set_accessible_name(self.check_panel, "Preset settings to apply")
        self.check_panel.SetHelpText("Tab to each optional change. Scroll to reach more changes.")
        self.check_panel.SetMinSize(dip_size(self, -1, 100))
        self.check_sizer = wx.BoxSizer(wx.VERTICAL)
        self.check_panel.SetSizer(self.check_sizer)
        self.check_panel.SetupScrolling(
            scroll_x=True, rate_x=dip(self, 12), rate_y=dip(self, 12), scrollIntoView=True
        )
        root.Add(self.check_panel, 1, wx.ALL | wx.EXPAND, pad)
        self.apply = wx.Button(self, wx.ID_OK, label="Apply selected changes")
        self.apply.SetHelpText("Confirm only the checked setting changes.")
        cancel_label = "Skip for now" if first_run else "Cancel"
        self.cancel = wx.Button(self, wx.ID_CANCEL, label=cancel_label)
        self.cancel.SetHelpText("Leave without applying the preset.")
        buttons = wx.StdDialogButtonSizer()
        buttons.AddButton(self.apply)
        buttons.AddButton(self.cancel)
        buttons.Realize()
        root.Add(buttons, 0, wx.ALL | wx.EXPAND, pad)
        self.SetSizer(root)
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="Apply selected changes",
            cancel_id=wx.ID_CANCEL,
            cancel_label=cancel_label,
        )
        self.cancel.SetDefault()
        self.cards.Bind(wx.EVT_LISTBOX, self._changed)
        self.play.Bind(wx.EVT_BUTTON, self._play)
        self.stop.Bind(wx.EVT_BUTTON, self._stop)
        preferred = "answer_list" if first_run else model.current.look
        index = next(
            (
                i
                for i, card in enumerate(model.cards)
                if card.enabled and card.preset.settings.look == preferred
            ),
            next((i for i, card in enumerate(model.cards) if card.enabled), 0),
        )
        self.cards.SetSelection(index)
        self._changed(None)
        self.Fit()
        size_window_for_reading(self)
        self.cards.SetFocus()

    def _changed(self, _event) -> None:
        selected = self.cards.GetSelection()
        if selected == wx.NOT_FOUND:
            return
        card = self._model.cards[selected]
        review = self._model.review(card.preset.id)
        if self._review is not None and self._review.card == review.card:
            return
        self._stop(None)
        self._review = review
        self.check_sizer.Clear(True)
        self.change_checks = []
        self.description.ChangeValue(
            card.preset.description
            + "\n\nIllustrative sample: "
            + card.preset.sample
            + "\n\n"
            + ("Available in this window." if card.enabled else card.unavailable_reason)
        )
        if review.proposal is not None:
            for label in review.change_rows:
                box = wx.CheckBox(self.check_panel, label=label)
                box.SetValue(True)
                box.SetHelpText("Uncheck to leave this setting unchanged.")
                self.check_sizer.Add(box, 0, wx.ALL, dip(self, 2))
                self.change_checks.append(box)
        self.apply.Enable(review.proposal is not None)
        self.play.Enable(self._current_context())
        self.check_panel.Layout()
        self.check_panel.FitInside()
        self.check_panel.Scroll(0, 0)
        self.Layout()

    def _preview_event(self, generation: int, state: PreviewState) -> None:
        if self._closed or generation != self._generation:
            return
        if not self._current_context() or not self._selection_current():
            self._stop(None)
            self.preview_status.SetLabel("Learning context or selection changed. Sample stopped.")
            return
        if state == "unavailable":
            self._preview_timer.Stop()
            self._fallback()
            return
        message = {
            "playing": "Sample playing locally.",
            "finished": "Sample finished.",
            "failed": "Sample could not play.",
            "unavailable": "No installed local voice.",
        }[state]
        self.preview_status.SetLabel(message)
        self.stop.Enable(state == "playing")
        if state != "playing":
            self._preview_timer.Stop()

    def _check_preview_context(self, _event) -> None:
        if not self._current_context():
            self._stop(None)
            self.preview_status.SetLabel("Learning context changed. Sample stopped.")

    def _selection_current(self) -> bool:
        selected = self.cards.GetSelection()
        return bool(
            self._review is not None
            and selected != wx.NOT_FOUND
            and self._model.cards[selected] == self._review.card
        )

    def _fallback(self) -> None:
        if self._review is None or not self._current_context() or not self._selection_current():
            return
        self.preview_status.SetLabel(
            "No installed local voice. Sample available as text and accessibility announcement."
        )
        self._announce(illustrative_sample(self._review))
        self.stop.Enable(False)

    def _play(self, _event) -> None:
        if self._closed or self._review is None:
            return
        if not self._current_context():
            self._check_preview_context(None)
            return
        if not self._selection_current():
            return
        self._stop(None)
        if self._preview is None:
            self._fallback()
            return
        generation = self._generation
        self._preview_timer.Start(100)
        self._preview.play(
            illustrative_sample(self._review),
            lambda state: wx.CallAfter(self._preview_event, generation, state),
        )

    def _stop(self, _event) -> None:
        self._generation += 1
        self._preview_timer.Stop()
        if self._preview is not None:
            self._preview.stop()
        self.stop.Enable(False)
        self.preview_status.SetLabel("No preview is playing.")

    def selection(self) -> tuple[CardReview, tuple[PreferenceField, ...]] | None:
        review = self._review
        if review is None or review.proposal is None:
            return None
        return review, tuple(
            field
            for field, box in zip(review.proposal.changed_fields, self.change_checks, strict=True)
            if box.GetValue()
        )

    def finish(self) -> None:
        self._closed = True
        self._stop(None)


def choose_learning_preset(
    parent: wx.Window,
    settings: EditorDictationSettings,
    current_look: LookId,
    capabilities: LearningCapabilities,
    *,
    first_run: bool,
    screen_reader_active: bool,
    announce: Callable[[str], None],
    preview: SamplePreview | None = None,
    current_capabilities: Callable[[], LearningCapabilities] | None = None,
    current_context: Callable[[], bool] = lambda: True,
) -> LearningResult | None:
    if not current_context() or (first_run and settings.agent_first_run_seen):
        return None
    dialog = AgentLearningDialog(
        parent,
        chooser_for(settings, current_look, capabilities),
        first_run=first_run,
        announce=announce,
        preview=preview if preview is not None else available_agent_preview(settings),
        current_context=current_context,
    )
    try:
        accepted = show_modal_dialog(dialog, "Agent learning presets") == wx.ID_OK
        if not current_context():
            return None
        if accepted:
            selected = dialog.selection()
            if selected is None:
                return None
            current = current_capabilities() if current_capabilities else capabilities
            if not current_context():
                return None
            try:
                return accept_review(
                    settings,
                    current_look,
                    *selected,
                    capabilities=current,
                    first_run=first_run,
                )
            except ValueError as error:
                announce(str(error))
                return None
        if first_run:
            return skip_first_run(settings, capabilities, screen_reader_active=screen_reader_active)
        return None
    finally:
        dialog.finish()
        dialog.Destroy()
