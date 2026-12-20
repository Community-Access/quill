"""The live services behind Locked Dictation: capture, recovery copy, insertion.

Split out of ``main_frame_dictation_hotkeys`` (GATE-11). It adapts the wx-free
:class:`~quill.core.speech.dictation.DictationController` to the MainFrame: it
records from the microphone, secures audio in the recovery repository before
transcription, inserts the transcript as one undoable edit -- and only when the
document is still the one the dictation began in -- and clears the recovery copy
once the words have landed.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from quill.ui.main_frame_dictation_hotkeys import DictationHotkeysMixin

logger = logging.getLogger(__name__)

#: How long a recording whose transcript was inserted is kept (PRD 22.3: zero
#: means never keep a completed recording). Recordings that were NOT inserted
#: are never swept; they wait for the user in Dictation History.
COMPLETED_RETAIN_SECONDS = 0.0


def _document_moved(frame: Any, ctx: Any) -> bool:
    """True when the document the dictation began in is no longer the one in front.

    Offsets captured at the start of recording are meaningless in another tab or
    after earlier text was typed or deleted; inserting there replaces unrelated
    words (#2441), so the controller defers to review instead.
    """
    document = getattr(frame, "document", None)
    if ctx.document_id and str(id(document)) != ctx.document_id:
        return True
    revision = getattr(document, "revision", None)
    return isinstance(revision, int) and revision != ctx.document_revision


class _LiveDictationServices:
    """``DictationServices`` implementation backed by the MainFrame mixin."""

    def __init__(self, frame: DictationHotkeysMixin) -> None:
        self._frame = frame
        self._recorder: Any = None
        self._repo: Any = None

    def _repository(self) -> Any:
        if self._repo is None:
            from quill.core.speech.dictation import DictationRecoveryRepository

            self._repo = DictationRecoveryRepository()
        return self._repo

    def start_capture(self, session: Any) -> None:
        from quill.core.speech.capture import MicRecorder
        from quill.core.speech.service import load_input_device

        device = load_input_device()
        logger.info("dictation: capture start, mic index=%s", device)
        recorder = MicRecorder()
        recorder.start(device)  # raises on failure -> MIC_UNAVAILABLE
        self._recorder = recorder

    def stop_capture(self, session: Any) -> Path | None:
        recorder = self._recorder
        self._recorder = None
        if recorder is None:
            logger.info("dictation: stop_capture with no active recorder")
            return None
        try:
            try:
                path = recorder.stop()
            except Exception as exc:  # noqa: BLE001 - the recorder still holds the audio (#2307)
                logger.warning("dictation: temp WAV write failed (%s); trying recovery store", exc)
                path = self._write_to_recovery_store(recorder, session)
            try:
                size = Path(path).stat().st_size
            except OSError:
                size = -1
            logger.info("dictation: capture stopped, wav=%s size=%d bytes", path, size)
            if 0 <= size <= 44:  # WAV header only, no audio frames
                logger.warning("dictation: WAV has no audio — check mic selection / OS mic access")
            return path
        except Exception as exc:  # noqa: BLE001 - capture cleanup must not raise over the result
            logger.warning("dictation: stop_capture failed: %s", exc)
            return None

    def _write_to_recovery_store(self, recorder: Any, session: Any) -> Path:
        """Last resort when the temp volume refused the WAV: write it where recovery lives.

        ``MicRecorder.stop`` keeps the frames in memory when its write fails, so
        the recording is still ours to save somewhere else (#2307). The result is
        moved to its final name by ``save_audio``.
        """
        from quill.core.speech.capture import write_wav_pcm16
        from quill.core.speech.dictation.recovery import recovery_root

        root = recovery_root()
        root.mkdir(parents=True, exist_ok=True)
        path = root / f"{session.session_id}-pending.wav"
        write_wav_pcm16(path, recorder.captured_frames())
        return path

    def pause_capture(self, session: Any) -> None:
        if self._recorder is not None:
            self._recorder.pause()

    def resume_capture(self, session: Any) -> None:
        if self._recorder is not None:
            self._recorder.resume()

    def discard_capture(self, session: Any) -> None:
        recorder = self._recorder
        self._recorder = None
        if recorder is None:
            return
        try:
            path = recorder.stop()
            Path(path).unlink(missing_ok=True)
        except Exception:  # noqa: BLE001 - discarding must never raise
            pass

    def save_audio(self, session: Any, wav_path: Path) -> None:
        try:
            self._repository().save_audio(session, wav_path)
        except Exception:  # noqa: BLE001 - recovery write must not wedge the machine
            from quill.ui.dictation_history_dialog import say_not_kept

            say_not_kept(self._frame)  # once a session, never silent (FUX-05)

    def transcribe(self, session: Any) -> None:
        # The whole worker — silence pre-pass, engine call, profile
        # replacements, controller callbacks — lives in its own module
        # (GATE-11 extraction; the pipeline order is documented there).
        from quill.ui.dictation_transcription import start_transcription

        start_transcription(self._frame, session)

    def insert(self, session: Any, text: str) -> bool:
        frame = self._frame
        editor = getattr(frame, "editor", None)
        if editor is None or frame._document_is_read_only():
            return False  # defer to recovery/review
        ctx = session.context
        if _document_moved(frame, ctx):
            return False  # a different tab, or the text changed: defer to review
        full = editor.GetValue()
        start, end = ctx.selection_start, ctx.selection_end
        if not (0 <= start <= end <= len(full)):
            caret = editor.GetInsertionPoint()
            start = end = caret
        frame._atomic_replace(start, end, text)
        frame.document.set_text(editor.GetValue())
        return True

    def feedback(self, event: Any, session: Any) -> None:
        from quill.core.speech.dictation.controller import FeedbackEvent

        if event is FeedbackEvent.INSERTED and session is not None:
            self._settle_recovery(session)
        elif (
            event is FeedbackEvent.NO_SPEECH
            and session is not None
            and getattr(session, "transcription_state", "") == "empty"
        ):
            # A take with no recognized speech was saved as pending before it was
            # transcribed; record that it is settled, so it is cleaned up under
            # the same retention as a completed one and never announced at the
            # next launch as a dictation that was never inserted (row 23, #3320).
            self._settle_recovery(session)
        elif event is FeedbackEvent.REVIEW and session is not None:
            self._keep_transcript_for_review(session)
        self._frame._dictation_feedback(event, session)

    def _keep_transcript_for_review(self, session: Any) -> None:
        """Write the deferred transcript to the recovery store (#3315).

        Only the audio was saved before transcription; the text lived in the
        session the controller then dropped, so History showed "(no transcript
        yet)" while the user had been told it was saved for review.
        """
        text = getattr(session, "transcript", "") or ""
        if not text:
            return
        try:
            self._repository().save_transcript(session, text)
        except Exception:  # noqa: BLE001 - the audio is still kept; never disturb the flow
            logger.warning("dictation: could not keep the transcript for review", exc_info=True)

    def _settle_recovery(self, session: Any) -> None:
        """Record that the transcript landed, then drop the recording (#2359).

        The sidecar was written as not inserted before transcription began, and
        only the in-memory session learned otherwise, so every dictation kept
        its microphone audio forever and was announced as "never inserted" at
        every launch. Completed recordings are kept for ``COMPLETED_RETAIN_SECONDS``.
        """
        try:
            repo = self._repository()
            repo.save_metadata(session)
            repo.cleanup_expired(retain_seconds=COMPLETED_RETAIN_SECONDS)
        except Exception:  # noqa: BLE001 - housekeeping must not disturb the insertion
            logger.warning("dictation: could not clear the recovery copy", exc_info=True)

    def microphone_busy(self, sentence: str) -> None:
        """Another program has the family's microphone (D-11): say who."""
        self._frame._play_speech_sound("windows_dictation_error")
        self._frame._set_status(sentence)
        self._frame._announce(sentence, force=True)

    def now(self) -> float:
        return time.time()
