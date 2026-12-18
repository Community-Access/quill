"""The keyboard-accessible output choices in Transcribe a Recording."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

import wx

from quill.core.transcription import reader_store
from quill.core.transcription.options import TIMESTAMP_CHOICES
from quill.core.transcription.recording_output import Episode, RecordingOutput
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.spin_value import spin_value
from quill.ui.spoken_name import set_spoken_name
from quill.ui.transcript_reader_commands import TIME_NAMES
from quill.ui.transcript_reader_save import FORMATS

TITLE = "Output and Sections"
SECTIONS = {
    "chapters": "Use existing chapters",
    "find": "Find chapters from the words and pauses",
    "none": "No sections",
}
PUT = {"new": "In a new document", "cursor": "At the cursor"}
_PAD = 6


@dataclass(frozen=True, slots=True)
class OutputChoice:
    destination: str
    output: RecordingOutput

    @classmethod
    def defaults(cls, app: str, episode: Episode | None = None) -> OutputChoice:
        if episode is not None:
            destination = "episode" if episode.start_ms is None else "chapter"
            fmt = "md"
        elif app == "QUILL Transcribe":
            destination, fmt = "review", "docx"
        else:
            destination, fmt = "new", "document"
        chosen = reader_store.recording_format(app, fmt)
        options = reader_store.load_options()
        return cls(
            destination,
            RecordingOutput(
                format=chosen,
                episode=episode,
                show_speakers=options.show_speakers,
                timestamps=options.timestamps,
                interval_minutes=options.interval_minutes,
            ),
        )

    @property
    def summary(self) -> str:
        where = PUT.get(
            self.destination,
            "Review Transcript" if self.destination == "review" else "Cast library",
        )
        fmt = FORMATS.get(self.output.format, "Document")
        return f"{where}. {fmt}. {SECTIONS[self.output.sections]}."

    def details(self, purpose: str) -> list[str]:
        if purpose == "wordpress":
            return ["WordPress review. Offline only."]
        if purpose == "offline":
            return [self.summary, "Only models on this computer are shown."]
        if purpose == "ai":
            return [
                self.summary,
                "Choose a configured cloud service in Speech model, or work offline.",
            ]
        return [self.summary]

    def duration(self, seconds: float) -> float:
        from quill.core.windows_dictation.cloud_file_consent import recording_seconds

        return recording_seconds(self.output.episode, seconds)


class OutputDialog(wx.Dialog):
    """Edit a copy. Escape leaves the recording dialog and all preferences intact."""

    def __init__(self, parent: Any, choice: OutputChoice) -> None:
        super().__init__(parent, title=TITLE)
        self.pad = self.FromDIP(_PAD)
        self.initial = choice
        self.root = wx.BoxSizer(wx.VERTICAL)
        output = choice.output
        self.place = None
        formats = FORMATS.copy()
        if choice.destination in PUT:
            self.place = self._choose(
                "&Put the transcript",
                PUT,
                choice.destination,
                "Open Result makes a new document or inserts at the active cursor. "
                "A selected passage is kept. Nothing changes while the job runs.",
            )
            formats = {"document": "Document", **formats}
        self.formats = formats
        self.format = self._choose(
            "Output &format",
            formats,
            output.format,
            "Document opens the structured words in the editor. Other formats preselect "
            "Save Transcript As. Caption files always keep timing.",
        )
        self.sections = self._choose(
            "&Sections",
            SECTIONS,
            output.sections,
            "Use the file or episode's chapters, find chapters locally with Cast's "
            "chapter finder, or leave the recording unsectioned.",
        )
        self.speakers = wx.CheckBox(self, label="S&how speakers")
        self.speakers.SetValue(output.show_speakers)
        self.speakers.SetHelpText(
            "Display any speaker labels. Hiding them leaves the speaker information intact."
        )
        self.root.Add(self.speakers, 0, wx.ALL, self.pad)
        self.times = self._choose(
            "&Timestamps",
            dict(zip(TIMESTAMP_CHOICES, TIME_NAMES, strict=True)),
            output.timestamps,
            "Where times appear in the structured transcript. The private text copy "
            "has its own Add timestamps checkbox.",
        )
        self.root.Add(wx.StaticText(self, label="Every how many &minutes?"), 0, wx.LEFT, self.pad)
        self.minutes = wx.SpinCtrl(self, min=1, max=1440, initial=output.interval_minutes)
        self.minutes.SetName("Every how many minutes")
        set_spoken_name(self.minutes, self.minutes.GetName())
        self.minutes.SetHelpText("For Every N minutes, choose 1 to 1,440 minutes.")
        self.root.Add(self.minutes, 0, wx.EXPAND | wx.ALL, self.pad)
        self.times.Bind(wx.EVT_CHOICE, lambda _event: self._interval())
        self._interval()
        self.root.Add(
            self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, self.pad
        )
        self.SetSizerAndFit(self.root)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        (self.place if self.place is not None else self.format).SetFocus()

    def _choose(self, label: str, names: dict[str, str], value: str, help_text: str) -> wx.Choice:
        self.root.Add(wx.StaticText(self, label=label + ":"), 0, wx.LEFT | wx.TOP, self.pad)
        control = wx.Choice(self, choices=list(names.values()))
        control.SetName(label.replace("&", ""))
        control.SetHelpText(help_text)
        control.SetSelection(list(names).index(value))
        self.root.Add(control, 0, wx.EXPAND | wx.ALL, self.pad)
        return control

    def _interval(self) -> None:
        self.minutes.Enable(TIMESTAMP_CHOICES[self.times.GetSelection()] == "interval")

    def value(self) -> OutputChoice:
        where = (
            self.initial.destination
            if self.place is None
            else tuple(PUT)[self.place.GetSelection()]
        )
        output = replace(
            self.initial.output,
            format=tuple(self.formats)[self.format.GetSelection()],
            show_speakers=self.speakers.GetValue(),
            sections=tuple(SECTIONS)[self.sections.GetSelection()],
            timestamps=TIMESTAMP_CHOICES[self.times.GetSelection()],
            interval_minutes=spin_value(self.minutes),
        )
        return OutputChoice(where, output)


def change_options(parent: Any) -> None:
    dialog = OutputDialog(parent, parent.result)
    try:
        if show_modal_dialog(dialog, TITLE) == wx.ID_OK:
            parent.result = dialog.value()
            parent._describe()
    finally:
        dialog.Destroy()
        parent.options_button.SetFocus()


def configure(dialog: Any, root: Any, choice: OutputChoice) -> None:
    dialog.result = choice
    episode = choice.output.episode
    if dialog.purpose == "wordpress":
        dialog.file.SetEditable(False)
        dialog.file.SetName("WordPress recording")
        dialog.file.SetHelpText(
            "The selected episode or Media Library file. Processing stays offline."
        )
        dialog.timestamps.Hide()
        dialog.output.SetLabel("Uses a model on this computer for the WordPress draft.")
        dialog.output.SetHelpText("Cancel returns without making a transcript or uploading audio.")
        return
    if dialog.purpose in ("radio", "radio-safe"):
        dialog.file.SetEditable(False)
        dialog.file.SetName("Saved Radio recording")
        dialog.file.SetHelpText(
            "Your selected Radio recording. Cancel to choose another recording in Radio. "
            "For OpenAI, choose Add a Cloud Service to refresh its model list."
        )
    if episode is not None:
        # Never let a different dropped file inherit this episode's identity or bounds.
        dialog.file.SetEditable(False)
        dialog.file.SetName("Recording for " + episode.title)
        dialog.file.SetHelpText("This recording belongs to the selected Cast episode or chapter.")
    button = dialog.options_button = wx.Button(dialog, label="O&utput and Sections...")
    button.SetHelpText(
        "Choose where the transcript goes, format, chapters, speaker labels and timestamps. "
        "About this model and this recording includes your choices."
    )
    button.Bind(wx.EVT_BUTTON, lambda _event: change_options(dialog))
    root.Add(button, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, dialog.FromDIP(_PAD))
