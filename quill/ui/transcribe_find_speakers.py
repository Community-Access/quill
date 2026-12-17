"""Transcribe a Recording's Find speakers check box (transcription plan, section 4).

One check box in the shared window (QUILL, QUILL Lite and QUILL Transcribe all
open it with Shift+F5), off unless the person checks it and remembered after
that. Checked, the transcript says who speaks -- "Speaker 1", "Speaker 2" -- at
each change of speaker, found on this computer before the words with the newer
model (:mod:`quill.core.windows_dictation.speakers_first`), or after them with
the older pair (:mod:`quill.core.windows_dictation.file_speakers`).

**Its model is a download.** Checking it when no speaker model is ready asks
whether to get the newer one (with onnxruntime where the program has none),
and Yes opens the same Speech Models window
every other model is downloaded in, on its row, so the source, size,
licence, consent, progress and Cancel Download are the ones people already
know. Declined, the box quietly goes back to unchecked (the reader already
says "not checked"); if the models are still missing after Speech Models
closes, one sentence says so. Remembered on but the models gone, the box opens
unchecked without changing the stored choice (:func:`should_remember`), so
checking it makes the offer.

Checked, the window's estimate adds what speaker finding costs
(:meth:`FindSpeakersOption.estimate_lines`).

A later phase redesigns this window (the number of speakers, and Find
speakers on by default in Cast and Transcribe); this is the minimal switch.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Literal

import wx

__all__ = ["FindSpeakersOption", "Offer", "offer_speaker_models", "should_remember"]

_PAD = 8
#: How the offer ended: declined, Yes but the models are still missing, or ready.
Offer = Literal["declined", "missing", "ready"]
#: Said, a moment after Speech Models closes, when Yes did not end in a download.
NOT_DOWNLOADED = (
    "The speaker finding model was not downloaded; download it in Dictation "
    "Settings, Speech Models."
)
#: Long enough for the reader to finish the focus move back to the box.
_SAY_AFTER_MS = 300


def _ready() -> bool:
    from quill.core.windows_dictation.post_passes import speakers_ready

    return speakers_ready()


def should_remember(chosen: bool, stored: bool, ready: Callable[[], bool] = _ready) -> bool:
    """Whether to save *chosen* over *stored*. A remembered "on" whose models
    are gone opens unchecked; that is not the person changing their mind, so it
    is kept until they check the box and get the models, or uncheck it with the
    models here."""
    if chosen == stored:
        return False
    return chosen or ready()


def offer_speaker_models(
    parent: Any,
    announce: Callable[[str], None] | None = None,
    *,
    ready: Callable[[], bool] = _ready,
    open_models: Callable[..., Any] | None = None,
) -> Offer:
    """Ask to download speaker finding's newer model, through Speech Models."""
    import os

    from quill.core.windows_dictation.model_catalog_speakers import SPEAKER_FINDING_NEMOTRON
    from quill.core.windows_dictation.model_types import megabytes
    from quill.ui.dialog_contract import show_message_box
    from quill.ui.dictation_model_text import needs_runtime, runtime_bytes

    if os.environ.get("QUILL_SAFE_MODE") == "1":
        show_message_box(
            "Downloading speaker models is turned off in Safe Mode. "
            "You can still transcribe without speaker labels.",
            "Find Speakers",
            wx.OK | wx.ICON_INFORMATION,
            parent,
        )
        return "declined"
    model = SPEAKER_FINDING_NEMOTRON
    size = f"about {megabytes(model.download_bytes)} from Hugging Face"
    if needs_runtime(model):
        size += f", plus about {megabytes(runtime_bytes())} of supporting software"
    answer = show_message_box(
        f"Finding speakers needs a model that is not on this computer yet ({size}). "
        "It runs on this computer, and your recording is never sent anywhere for "
        "speaker finding. Open Speech Models to download it? Keep "
        "Speech Models open until the download finishes.",
        "Find Speakers",
        wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        parent,
    )
    if answer != wx.YES:
        return "declined"
    if open_models is None:
        from quill.ui.dictation_models_dialog import open_speech_models

        open_models = open_speech_models
    open_models(parent, announce, select=model.id)
    return "ready" if ready() else "missing"


class FindSpeakersOption:
    """The check box, added to *root* in *dialog*; read :attr:`value` after OK.
    *on_change* runs whenever the box changes (the window's estimate)."""

    def __init__(
        self,
        dialog: Any,
        root: Any,
        *,
        value: bool = False,
        count: int = 0,
        announce: Callable[[str], None] | None = None,
        ready: Callable[[], bool] = _ready,
        offer: Callable[[Any, Callable[[str], None] | None], Offer] | None = None,
        on_change: Callable[[], None] | None = None,
        say_later: Callable[[int, Callable[[], None]], Any] | None = None,
    ) -> None:
        self._dialog = dialog
        self._announce = announce
        self._ready = ready
        self._offer = offer or offer_speaker_models
        self._on_change = on_change
        self._say_later = say_later or wx.CallLater
        self.box = wx.CheckBox(dialog, label="&Find speakers")
        # Remembered on, models gone: open unchecked, so checking makes the offer.
        self.box.SetValue(bool(value) and ready())
        self.box.SetHelpText(
            "Remembers your choice in this app. Works out who is speaking. Wherever "
            "the speaker changes, a new paragraph starts with Speaker 1:, Speaker 2: and so "
            "on, even in the middle of a sentence. Check the labels. It runs on this "
            "computer before transcribing, adding a few minutes for each hour of recording; "
            "the estimate below says how many. For this step nothing is sent online. "
            "Cloud transcription sends audio separately if you agree. "
            "Finding speakers needs a model on this computer. If it is missing, "
            "checking this offers to download it."
        )
        self._local_help = self.box.GetHelpText()
        self._local_choice = self.value
        self._service_choice = False
        self._remote_labels = False
        self.box.Bind(wx.EVT_CHECKBOX, self._on_tick)
        root.Add(self.box, 0, wx.ALL, _PAD)
        root.Add(wx.StaticText(dialog, label="&How many speakers:"), 0, wx.LEFT | wx.RIGHT, _PAD)
        self.count = wx.Choice(dialog, choices=["Not sure", *(str(n) for n in range(2, 9))])
        self.count.SetName("How many speakers")
        self.count.SetHelpText(
            "Choose Not sure to let Find speakers estimate the number of voices. "
            "If you know, choose 2 to 8. The right number helps avoid merging two voices "
            "or splitting one into several. This applies to the selected recordings only."
        )
        self.count.SetSelection(count - 1 if 2 <= count <= 8 else 0)
        self.count.Enable(self.value)
        root.Add(self.count, 0, wx.EXPAND | wx.ALL, _PAD)

    def for_model(self, model_id: str) -> None:
        """Google and Microsoft supply labels. OpenAI can use local finding."""
        from quill.core.windows_dictation.cloud_files import is_whole_file

        remote = is_whole_file(model_id)
        if remote == self._remote_labels:
            return
        if remote:
            self._local_choice = self.value
            self.box.SetValue(self._service_choice)
            self.box.SetHelpText(
                "Ask this service to label speakers as part of transcription. "
                "It chooses the number of voices. Check the labels afterwards."
            )
        else:
            self._service_choice = self.value
            self.box.SetValue(self._local_choice)
            self.box.SetHelpText(self._local_help)
        self._remote_labels = remote
        self.count.Enable(self.value and not remote)

    @property
    def speaker_count(self) -> int:
        if self._remote_labels:
            return 0
        index = self.count.GetSelection()
        return index + 1 if self.value and 1 <= index <= 7 else 0

    @property
    def value(self) -> bool:
        return bool(self.box.GetValue())

    def estimate_lines(self, audio_seconds: float) -> list[str]:
        """The estimate's extra sentence while checked, for *audio_seconds*."""
        if self._remote_labels or not self.value or audio_seconds <= 0:
            return []
        from quill.core.windows_dictation.model_catalog_speakers import speaker_minutes
        from quill.core.windows_dictation.post_passes import speaker_model_paths
        from quill.core.windows_dictation.speakers_nemotron import nemotron_ready

        # The model that will run; with neither, the one the offer downloads.
        newer = nemotron_ready() or speaker_model_paths() is None
        minutes = speaker_minutes(audio_seconds, newer=newer)
        unit = "minute" if minutes == 1 else "minutes"
        return [f"Finding speakers adds about {minutes} {unit}."]

    def _changed(self) -> None:
        self.count.Enable(self.value and not self._remote_labels)
        if self._on_change is not None:
            self._on_change()

    def _on_tick(self, event: Any) -> None:
        event.Skip()
        if self._remote_labels or not self.box.GetValue() or self._ready():
            self._changed()
            return
        outcome = self._offer(self._dialog, self._announce)
        if outcome == "ready":
            self._changed()
            return
        self.box.SetValue(False)
        self.box.SetFocus()
        self._changed()
        if outcome == "missing" and self._announce is not None:
            say = self._announce
            self._say_later(_SAY_AFTER_MS, lambda: say(NOT_DOWNLOADED))
