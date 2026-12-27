"""Ask Quill's voice question (Ctrl+F9): record, transcribe, send.

Extracted from :mod:`quill.ui.assistant_panel` to keep that module under its
GATE-11 budget. The panel owns the conversation and the busy state; this owns
the one rule the shortcut has to keep: **a voice question never starts a second
turn while a reply is pending** (#3576). Two turns at once ran two model calls
on one conversation, let the replies land in either order, and the second one
re-enabled the composer and silenced the "thinking" cue while the first was
still being written.
"""

from __future__ import annotations

import threading

from quill.ui.assistant_pending_proposal import WAITING_APPROVAL

#: Said when Ctrl+F9 is pressed while Quill is still answering.
STILL_ANSWERING = "Quill is still answering. Ask again when the answer arrives."


class AssistantVoiceQuestionMixin:
    """Mixed into the Ask Quill chat panel.

    Every attribute referenced here (``_wx``, ``_voice``, ``_recording``,
    ``_turn_in_flight``, ``_announce``, ``_set_busy``, ``_submit``, ``input``)
    is owned by that panel.
    """

    def _toggle_voice_question(self) -> None:
        if self._voice is None or not self._voice.input_available():
            self._announce(
                "Voice input is not available. Connect a microphone and install a "
                "speech-to-text model in Speech settings."
            )
            return
        if not self._recording:
            if getattr(self, "_pending", None) is not None:
                self._announce(WAITING_APPROVAL)
                return
            if self._turn_in_flight or self._transcribing_question:
                # Nothing is recorded and nothing changes: the composer stays
                # as it is and the thinking cue keeps running.
                self._announce(STILL_ANSWERING)
                return
            try:
                self._voice.start_recording()
            except Exception as exc:  # noqa: BLE001
                self._announce(f"Could not start recording: {exc}")
                return
            self._recording = True
            self._announce("Recording. Press Control F9 again to stop and send.")
            return

        self._recording = False
        self._announce("Transcribing your question")
        # A message typed and sent while the recording ran is already in
        # flight, and busy belongs to it: only a busy set here is cleared here.
        self._voice_question_set_busy = not self._turn_in_flight
        self._transcribing_question = True
        if self._voice_question_set_busy:
            self._set_busy(True)

        def worker() -> None:
            try:
                text = self._voice.stop_and_transcribe()
            except Exception as exc:  # noqa: BLE001
                self._wx.CallAfter(self._on_voice_question, "", str(exc))
                return
            self._wx.CallAfter(self._on_voice_question, text, "")

        threading.Thread(  # GATE-40-OK: STT worker; posts via CallAfter.
            target=worker, daemon=True
        ).start()

    def _on_voice_question(self, text: str, error: str) -> None:
        self._transcribing_question = False
        if self._voice_question_set_busy and not self._turn_in_flight:
            self._set_busy(False)
        self._voice_question_set_busy = False
        if error:
            self._announce(f"Could not transcribe: {error}")
            return
        text = (text or "").strip()
        if not text:
            self._announce("I didn't catch that. Please try again.")
            return
        if getattr(self, "_pending", None) is not None:
            composer = getattr(self, "input", None)
            if composer is not None and not composer.GetValue():
                composer.SetValue(text)
                self._announce("Your question is in the message box. " + WAITING_APPROVAL)
            else:
                self._announce(WAITING_APPROVAL)
            return
        if self._turn_in_flight:
            # A reply is pending, so this question waits rather than racing it.
            composer = getattr(self, "input", None)
            if composer is not None:
                composer.SetValue(text)
                self._announce(
                    "Quill is still answering. Your question is in the message box. "
                    "Press Enter to send it when the answer arrives."
                )
            else:
                self._announce(STILL_ANSWERING)
            return
        self._submit(text)

    # Class-level defaults, so a panel built without running ``__init__`` (as
    # the tests do) still has them.
    _turn_in_flight = False
    _transcribing_question = False
    _voice_question_set_busy = False
