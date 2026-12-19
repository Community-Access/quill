"""How one durable transcription's ending is told: words, tone, notice and toast.

Moved out of :mod:`quill.ui.transcription_queue_runtime` (at its 600-line cap)
when the ending gained a toast and a success tone (complete.md section 7,
R-NOTIFY). The runtime calls :func:`report_outcome` once, from ``_finish``.

Every ending is told once, in words (:func:`quill.ui.transcription_notify.tell`):
spoken and brailled when the app is in front, a toast when it is not, and
spoken in the background when no toast was really shown.

* **Stopped**: always spoken; no toast, because the person stopped it.
* **Failed**: the error tone always (failures are outside ``action_feedback``),
  the reason and the next step. The notice points to the failed job in
  Progress. Quiet Hours never hold it back. When it failed part way and the
  words before it were saved (#4694 row 48), the notice names that transcript.
* **Finished**: the success tone if ``action_feedback`` asks for it; the
  sentence says how long, how many words and speakers, and where Notifications
  is. The notice names the transcript and the job.
* **Saved nothing, or could not be kept in Notifications**: spoken, with no
  toast, because the toast would promise a transcript that is not there.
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
_RETRY = "Open Progress and choose Retry to try again."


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


def _with_speakers(sentence: str, speakers: int | None) -> str:
    """ "..., 1,804 words, 3 speakers, in 3 minutes." -- two or more only."""
    if not speakers or speakers < 2:
        return sentence
    head, found, tail = sentence.rpartition(", in ")
    if not found:
        return f"{sentence} {speakers} speakers."
    return f"{head}, {speakers} speakers, in {tail}"


def _notifications_where(host: Any) -> str:
    """ "Open Notifications (Help, Notifications) to read the transcript." """
    where = getattr(host, "_dictation_notifications_where", None)
    place = str(where() if callable(where) else "").strip()
    if place:
        return f"Open Notifications ({place}) to read the transcript."
    return "Open Notifications to read the transcript."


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
        elif result.output_id:  # the words before the failure were kept (#4694 row 48)
            summary = f"Could not finish transcribing {name}."
        else:
            summary = f"Could not transcribe {name}."
        if not has_worker_result:
            report_notice_failure(
                entry,
                queue_notice(
                    entry,
                    title=f"Transcription failed: {name}",
                    body=f"{reason} {_RETRY}",
                    target=notification_targets.for_transcription_job(_job_id(entry)),
                    category="error",
                ),
                f"The outcome for {name} could not be kept in Notifications.",
            )
        target = (
            notification_targets.for_transcript(result.output_id, _job_id(entry))
            if result.output_id
            else notification_targets.for_transcription_job(_job_id(entry))
        )
        retarget_notice(entry, target)
        if result.notice_error:
            reason += f" The outcome could not be kept in Notifications. {result.notice_error}"
        keep_outcome(_ACTION, summary, object_name=name, failed=True, reason=reason)
        notify.tell(
            host,
            transcription_notify.transcription_failed(
                name, f"{plain(error).rstrip()} {_RETRY}", target=target
            ),
            f"{summary} {reason.rstrip()} {_RETRY}",
            cue=SoundEvent.WINDOWS_DICTATION_ERROR,
        )
        return
    sentence = _with_speakers(done_sentence(name, transcript), _speakers(transcript))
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
        sentence += " " + _notifications_where(host)
    else:
        sentence += " No transcript text was produced."
    keep_outcome(_ACTION, sentence, object_name=name)
    if result.notice_error or not text.strip():
        # Something went wrong, or nothing came of it: words, and no toast
        # promising a transcript that is not there.
        host._dictation_say(sentence)
        return
    notice = transcription_notify.transcription_finished(
        _display_name(entry),
        minutes=_minutes(transcript),
        speakers=_speakers(transcript),
        target=target,
    )
    notify.tell(host, notice, sentence, cue=notify.success_cue(host))
