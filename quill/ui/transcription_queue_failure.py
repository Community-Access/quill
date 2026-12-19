"""How a durable transcription that failed or was stopped is wrapped up.

Moved out of :mod:`quill.ui.transcription_queue_runtime` (at its 600-line cap)
when a failure gained a second outcome (#4694 row 48): a recording that fails
part way -- an OpenAI rate limit on the ninth minute, say -- still carries the
words recognised before it (``FileTranscribeError.partial``). Those are saved
exactly as a finished transcript is, and the job is still marked failed, with a
sentence that says how far it got: "Transcribed the first 8 minutes, then
stopped: ...". Throwing them away would make the person pay for the same
minutes again just to read what was already heard.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.ui.transcription_queue_notices import queue_notice
from quill.ui.transcription_queue_state import Result

__all__ = ["failed_result", "keep_partial"]


def _heard_until(transcript: Any) -> float:
    """Where the saved words end: the last phrase's end, else the audio read."""
    paragraphs = getattr(transcript, "paragraphs", ()) or ()
    end = paragraphs[-1].end if paragraphs else None
    return float(end if end is not None else getattr(transcript, "audio_seconds", 0.0) or 0.0)


def keep_partial(entry: Any, error: BaseException) -> tuple[BaseException, str, str]:
    """Save what *error* heard before it failed; return the error to report and the output.

    Returns ``(error, "", "")`` unchanged when there is nothing to keep or the
    words could not be saved, so the plain failure is reported as before.
    """
    from quill.core.windows_dictation.file_models import spoken_length
    from quill.core.windows_dictation.file_transcribe import FileTranscribeError, plain

    partial = getattr(error, "partial", None)
    if partial is None:
        return error, "", ""
    host = entry.host
    text = partial.text(entry.job.timestamps)
    if not text.strip():
        return error, "", ""
    try:
        transcript_id = host._dictation_save_transcript(text)
        path = Path(host._dictation_data_dir()) / "dictation" / "transcripts"
        transcript_path = str(path / f"{transcript_id}.txt")
    except Exception:  # noqa: BLE001 - nothing was kept; report the failure as it was
        return error, "", ""
    from quill.core.transcription.reader_source import save_result

    try:
        save_result(Path(transcript_path), text, partial, entry.job.path.name, entry.job)
    except (OSError, ValueError, OverflowError):
        pass  # the text is saved; only reader timings are missing
    sentence = (
        f"Transcribed the first {spoken_length(_heard_until(partial))}, "
        f"then stopped: {plain(error)} The transcript so far is saved."
    )
    kept = FileTranscribeError(sentence)
    kept.partial = partial
    return kept, transcript_id, transcript_path


def failed_result(entry: Any, error: BaseException) -> Result:
    """Keep any partial words, write the failed or canceled notice, and return the result."""
    from quill.core import notification_targets
    from quill.core.windows_dictation.file_transcribe import TranscriptionCancelled, plain

    name = entry.job.path.name
    job_id = entry.queue_job.id
    canceled = isinstance(error, TranscriptionCancelled)
    output_id = output_path = ""
    if not canceled:
        error, output_id, output_path = keep_partial(entry, error)
    if canceled:
        target = ""
    elif output_id:
        target = notification_targets.for_transcript(output_id, job_id)
    else:
        target = notification_targets.for_transcription_job(job_id)
    notice_saved = queue_notice(
        entry,
        title=f"Transcription {'canceled' if canceled else 'failed'}: {name}",
        body=plain(error) if canceled else f"{plain(error)} Open Progress and choose Retry.",
        target=target,
        category="warning" if canceled else "error",
    ).result()
    return Result(
        transcript=getattr(error, "partial", None),
        error=error,
        notice_error="" if notice_saved else entry.notice_error,
        output_id=output_id,
        output_path=output_path,
    )
