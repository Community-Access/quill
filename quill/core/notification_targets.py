"""What a notification points back at, written down so Enter can follow it.

A notice records what happened; this records *what it was about*. Reading
"3 new episodes -- The Allusionist" with no way to reach the show is half a
feature: the list is a log rather than a door, and a way back to the thing
itself was the other half of the reason to keep one.

### Why the ids are prefixed

A show id and a stream URL are both opaque strings, and an app handed one
without being told which it has can only guess. The prefixes here are the two
:mod:`quill.core.radio.item_notes` already uses, for the same question --
``show:`` and ``stream:`` -- so "which row is this about" has one vocabulary
across the product rather than two that drift apart.

**A bare string is a show id.** The first 3.1.0 notices stored the show id with
no prefix and are still in people's files; reading one as a show is what keeps
Enter working on a notification written before this module existed.

### Transcriptions and speech-model downloads

A finished transcription names **its job and where its result went**
(``dictation-transcript:<transcript id>?job=<job id>``): the transcript is the
private ``dictation/transcripts/<id>.txt`` in the data folder that raised it,
and the job is its row in Progress. A failed one has no
result, so it names only the job (``transcription-job:<job id>``), and a speech
model download names the attempt (``model-download:<work id>``). Every app that
reads the shared list understands all three, so a notice QUILL raised opens in
QUILL Cast and Quill Radio too (complete.md section 7, R-NOTIFY).

wx-free, no I/O, no dependencies: every app that raises or follows a notice
reads the same functions.
"""

from __future__ import annotations

__all__ = [
    "KIND_AI_TASK",
    "ai_task_parts",
    "KIND_MODEL_DOWNLOAD",
    "KIND_SHOW",
    "KIND_STREAM",
    "KIND_TRANSCRIPT",
    "KIND_TRANSCRIPTION_JOB",
    "for_ai_task",
    "for_model_download",
    "for_show",
    "for_stream",
    "for_transcript",
    "for_transcription_job",
    "parse",
    "transcript_parts",
]

KIND_SHOW = "show"
KIND_STREAM = "stream"
#: A saved transcript; the prefix the queue has always written, kept as it was
#: so a notice from before the job was named still opens.
KIND_TRANSCRIPT = "dictation-transcript"
KIND_TRANSCRIPTION_JOB = "transcription-job"
KIND_MODEL_DOWNLOAD = "model-download"
#: An AI task window, or the app that ran a one-shot AI request (#2559):
#: ``ai-task:<app>|<key>``. Opened by :mod:`quill.ui.ai_task_notify`.
KIND_AI_TASK = "ai-task"

_KINDS = (
    KIND_SHOW,
    KIND_STREAM,
    KIND_TRANSCRIPT,
    KIND_TRANSCRIPTION_JOB,
    KIND_MODEL_DOWNLOAD,
    KIND_AI_TASK,
)
_JOB_MARK = "?job="
_HEX = frozenset("0123456789abcdef")


def for_show(show_id: str) -> str:
    """The target for a podcast, or ``""`` when there is no id to point at."""
    cleaned = str(show_id or "").strip()
    return f"{KIND_SHOW}:{cleaned}" if cleaned else ""


def for_stream(stream_url: str) -> str:
    """The target for a station, or ``""`` when it has no address."""
    cleaned = str(stream_url or "").strip()
    return f"{KIND_STREAM}:{cleaned}" if cleaned else ""


def for_transcript(transcript_id: str, job_id: str = "") -> str:
    """The target for a saved transcript, naming its job when there is one."""
    cleaned = str(transcript_id or "").strip().lower()
    if not cleaned:
        return ""
    job = str(job_id or "").strip()
    return f"{KIND_TRANSCRIPT}:{cleaned}{_JOB_MARK}{job}" if job else f"{KIND_TRANSCRIPT}:{cleaned}"


def for_transcription_job(job_id: str) -> str:
    """The target for a transcription with no result to open (one that failed)."""
    cleaned = str(job_id or "").strip()
    return f"{KIND_TRANSCRIPTION_JOB}:{cleaned}" if cleaned else ""


def for_model_download(model_id: str) -> str:
    """The target for a speech model download that finished or failed."""
    cleaned = str(model_id or "").strip()
    return f"{KIND_MODEL_DOWNLOAD}:{cleaned}" if cleaned else ""


def for_ai_task(app: str, key: str) -> str:
    """The target for an AI task notice: which app ran it and which window it was."""
    app_name = str(app or "").strip().replace("|", " ")
    cleaned = str(key or "").strip()
    return f"{KIND_AI_TASK}:{app_name}|{cleaned}" if app_name and cleaned else ""


def ai_task_parts(target: str) -> tuple[str, str]:
    """``(app, key)`` from an AI task target, or ``("", "")``."""
    kind, rest = parse(target)
    if kind != KIND_AI_TASK:
        return ("", "")
    app_name, _bar, key = rest.partition("|")
    return (app_name.strip(), key.strip()) if app_name.strip() and key.strip() else ("", "")


def transcript_parts(target: str) -> tuple[str, str]:
    """``(transcript id, job id)`` from a transcript target, or ``("", "")``.

    The transcript id must be the 32 lower-case hex digits the queue writes: it
    becomes a file name, so anything else is refused rather than trusted.
    """
    kind, rest = parse(target)
    if kind != KIND_TRANSCRIPT:
        return ("", "")
    identifier, _mark, job = rest.partition(_JOB_MARK)
    identifier = identifier.strip().lower()
    if len(identifier) != 32 or not set(identifier) <= _HEX:
        return ("", "")
    return (identifier, job.strip())


def parse(target: str) -> tuple[str, str]:
    """``(kind, id)`` for *target*, or ``("", "")`` when there is nothing.

    Only the kinds named above are recognised as prefixes, which matters more
    than it looks: a stream URL begins ``https:``, so splitting on the first
    colon and trusting whatever came back would read every station target as a
    kind called "https" and open nothing at all.
    """
    text = str(target or "").strip()
    if not text:
        return ("", "")
    kind, separator, rest = text.partition(":")
    if separator and kind in _KINDS:
        rest = rest.strip()
        return (kind, rest) if rest else ("", "")
    return (KIND_SHOW, text)
