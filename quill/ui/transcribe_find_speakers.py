"""Transcribe a Recording's Find speakers check box (transcription plan, section 4).

One check box in the shared window (QUILL, QUILL Lite and QUILL Transcribe all
open it with Shift+F5), off unless the person ticks it and remembered after
that. Ticked, the transcript says who speaks -- "Speaker 1", "Speaker 2" -- at
each change of speaker, found on this computer after the words are written
(:mod:`quill.core.windows_dictation.file_speakers`).

**Its two models are a download.** Ticking it when they are not on this
computer asks whether to get them, and Yes opens the same Speech Models window
every other model is downloaded in, on their row, so the source, size,
licence, consent, progress and Cancel Download are the ones people already
know. If they are still missing when that window closes, the box is cleared
again and says why, so the window never promises speakers it cannot find.

A later phase redesigns this window (the number of speakers, and Find
speakers on by default in Cast and Transcribe); this is the minimal switch.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import wx

__all__ = ["FindSpeakersOption", "offer_speaker_models"]

_PAD = 8


def _ready() -> bool:
    from quill.core.windows_dictation.post_passes import speakers_ready

    return speakers_ready()


def offer_speaker_models(
    parent: Any,
    announce: Callable[[str], None] | None = None,
    *,
    ready: Callable[[], bool] = _ready,
    open_models: Callable[..., Any] | None = None,
) -> bool:
    """Ask to download speaker finding's models, through Speech Models; return
    whether they are on this computer afterwards."""
    from quill.core.windows_dictation.model_catalog_speakers import SPEAKER_FINDING
    from quill.core.windows_dictation.model_types import megabytes
    from quill.ui.dialog_contract import show_message_box

    size = megabytes(SPEAKER_FINDING.download_bytes)
    answer = show_message_box(
        "Finding speakers needs two models that are not on this computer yet "
        f"({size} together, from Hugging Face). They run on this computer, and your "
        "recording is never sent anywhere. Open Speech Models to download them?",
        "Find Speakers",
        wx.YES_NO | wx.ICON_QUESTION,
        parent,
    )
    if answer != wx.YES:
        return False
    if open_models is None:
        from quill.ui.dictation_models_dialog import open_speech_models

        open_models = open_speech_models
    open_models(parent, announce, select=SPEAKER_FINDING.id)
    return ready()


class FindSpeakersOption:
    """The check box, added to *root* in *dialog*; read :attr:`value` after OK."""

    def __init__(
        self,
        dialog: Any,
        root: Any,
        *,
        value: bool = False,
        announce: Callable[[str], None] | None = None,
        ready: Callable[[], bool] = _ready,
        offer: Callable[[Any, Callable[[str], None] | None], bool] | None = None,
    ) -> None:
        self._dialog = dialog
        self._announce = announce
        self._ready = ready
        self._offer = offer or offer_speaker_models
        self.box = wx.CheckBox(dialog, label="&Find speakers")
        self.box.SetValue(bool(value))
        self.box.SetHelpText(
            "Off unless you check it, and remembered. Works out who is speaking and starts "
            "the text with Speaker 1, Speaker 2 and so on wherever the speaker changes. It "
            "runs on this computer after the words are written and adds about 6 to 7 minutes "
            "for an hour of recording; nothing is sent anywhere. It needs two small models "
            "(about 42 MB): if they are not here yet, checking this offers to download them."
        )
        self.box.Bind(wx.EVT_CHECKBOX, self._on_tick)
        root.Add(self.box, 0, wx.ALL, _PAD)

    @property
    def value(self) -> bool:
        return bool(self.box.GetValue())

    def _on_tick(self, event: Any) -> None:
        event.Skip()
        if not self.box.GetValue() or self._ready():
            return
        if self._offer(self._dialog, self._announce):
            return
        self.box.SetValue(False)
        if self._announce is not None:  # the box changed under the person's focus
            self._announce(
                "Find speakers is off: its models are not on this computer. Download them "
                "in Dictation Settings, Speech Models."
            )
        self.box.SetFocus()
