"""How one durable transcription's ending is told: words, tone, notice and toast.

Moved out of :mod:`quill.ui.transcription_queue_runtime` (at its 600-line cap)
when the ending gained a toast and a success tone (complete.md section 7,
R-NOTIFY). The runtime calls :func:`report_outcome` once, from ``_finish``.

* **Stopped**: always spoken; no toast, because the person stopped it.
* **Failed**: the error tone and the reason, always spoken (failures are
  outside ``action_feedback``); the notice is pointed at the job, and a toast
  says so when the app is not in front -- quiet hours never hold it back.
* **Finished**: the tone, the words or both, as ``action_feedback`` says; the
  notice names the transcript and the job, and a toast says "Transcript ready"
  when the app is not in front and its switches and quiet hours allow it.
"""

from __future__ import annotations

from typing import Any

from quill.ui.transcription_queue_notices import (
    queue_notice,
    report_notice_failure,
    retarget_notice,
)
from quill.ui.transcription_queue_state import Result, TranscriptPersistenceError

__all__ = ["report_outcome"]

_ACTION = "Transcribe"


def _job_id(entry: Any) -> str:
    return str(getattr(entry.queue_job, "id", "") or "")


def _display_name(entry: Any) -> str:
    """ "Episode 212": the job's own title where it has one, else the file's stem."""
    title = str(getattr(entry.job, "title", "") or "").strip()
    return title or entry.job.path.stem or entry.job.path.name


def _speakers(transcript: Any) -> int | None:
    found = getattr(transcript, "speakers", None)
    if isinstance(found, int):
        return found
    try:
        return len(found) if found is not None else None
    except TypeError:
        return None


def _minutes(transcript: Any) -> int | None:
    seconds = getattr(transcript, "audio_seconds", None)
    if not isinstance(seconds, (int, float)) or seconds <= 0:
        return None
    return max(1, round(seconds / 60))


def report_outcome(entry: Any, result: Result, *, has_worker_result: bool) -> None:
    """Tell the person how *entry* ended. ``result.error`` decides which ending."""
    from quill.core import notification_targets, transcription_notify
    from quill.core.sound_events import SoundEvent
    from quill.core.windows_dictation.file_transcribe import (
        TranscriptionCancelled,
        done_sentence,
        plain,
    )
    from quill.ui import transcription_notify as notify
    from quill.ui.outcome_report import keep_outcome

    host = entry.host
    name = entry.job.path.name
    transcript = result.transcript
    error = result.error
    if isinstance(error, TranscriptionCancelled):
        if not has_worker_result:
            report_notice_failure(
                entry,
                queue_notice(
                    entry,
                    title=f"Transcription canceled: {name}",
                    body="Transcription stopped.",
                    category="warning",
                ),
                f"The canceled transcription of {name} could not be kept in Notifications.",
            )
        sentence = (
            f"Stopped transcribing {name}. No transcript was kept; "
            "transcribe it again to start over."
        )
        keep_outcome(_ACTION, sentence, object_name=name)
        if result.notice_error:
            sentence += f" It could not be kept in Notifications. {result.notice_error}"
        host._dictation_say(sentence)
        return
    if error is not None:
        reason = plain(error)
        if isinstance(error, TranscriptPersistenceError):
            summary = f"Transcribed {name}, but could not save the transcript."
            reason = (
                f"The recording was transcribed, but the transcript could not be saved: {reason}"
            )
        else:
            summary = f"Could not transcribe {name}."
        if not has_worker_result:
            report_notice_failure(
                entry,
                queue_notice(
                    entry,
                    title=f"Transcription failed: {name}",
                    body=reason,
                    category="error",
                ),
                f"The outcome for {name} could not be kept in Notifications.",
            )
        target = notification_targets.for_transcription_job(_job_id(entry))
        retarget_notice(entry, target)
        if result.notice_error:
            reason += f" The outcome could not be kept in Notifications. {result.notice_error}"
        keep_outcome(_ACTION, summary, object_name=name, failed=True, reason=reason)
        host._dictation_cue(SoundEvent.WINDOWS_DICTATION_ERROR)
        host._dictation_say(f"{summary} {reason}")
        notify.raise_toast(
            host, transcription_notify.transcription_failed(name, plain(error), target=target)
        )
        return
    sentence = done_sentence(name, transcript)
    text = transcript.text(entry.job.timestamps)
    if transcript.notice:
        sentence += " " + transcript.notice
    target = ""
    if result.output_id:
        target = notification_targets.for_transcript(result.output_id, _job_id(entry))
        retarget_notice(entry, target)
    if result.notice_error:
        sentence += (
            " The transcript was saved privately, but its completion could not "
            f"be recorded in Notifications. {result.notice_error}"
        )
    elif text.strip():
        sentence += " Open Notifications to read the transcript."
    else:
        sentence += " No transcript text was produced."
    keep_outcome(_ACTION, sentence, object_name=name)
    if result.notice_error or not text.strip():
        # Something went wrong, or nothing came of it: never down to a tone.
        host._dictation_say(sentence)
    else:
        notify.announce_success(host, sentence)
        notify.raise_toast(
            host,
            transcription_notify.transcription_finished(
                _display_name(entry),
                minutes=_minutes(transcript),
                speakers=_speakers(transcript),
                target=target,
            ),
        )
