"""Enter on a notification, and the way back to what it was about.

The notification centre stores a *target* beside every notice
(:mod:`quill.core.notification_targets`) and hands it here when somebody opens
a row. Without this the list is a log: it tells you three episodes arrived and
leaves you to go and find the show yourself, which is the navigation the list
was supposed to save.

### Two apps, two doors, one resolution

Quill Radio and QUILL Cast write to one notification file, so either can be
showing a notice the other raised. What they do not share is a way to display a
podcast: Radio reveals it in the Browse Stations tree, Cast selects it in its
own library tree. The half that *is* shared -- read the target, find the show,
and say something true when it is gone -- lives in :func:`resolve_show`, and
the two doors are three lines each.

### What it says when it cannot

Every refusal here names the reason, because "nothing happened" is the one
outcome a screen reader cannot explain on its own. A subscription dropped
since the notice was written, a Subscriptions branch hidden in Choose Browse
Sources, a notice from before targets existed -- each gets its own sentence
rather than a shared shrug.
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "NOTHING_TO_OPEN",
    "open_in_cast",
    "open_in_radio",
    "open_transcription_notice",
    "resolve_show",
]

#: What the notification centre itself says for a notice with no target. Said
#: here too, so a target that no longer resolves and a target that never
#: existed do not read as two different kinds of failure.
NOTHING_TO_OPEN = "There is nothing to open for this one."

_GONE = "That podcast is not in your subscriptions any more."


def _say(host: Any) -> Any:
    return getattr(host, "_announce", None) or (lambda _m: None)


def resolve_show(target: str) -> tuple[Any, str]:
    """``(show, refusal)`` for *target* -- exactly one of the two is filled.

    The library is read fresh. A notice can be days old and the subscription
    behind it may have gone in the meantime, which is a normal thing to have
    happened and worth saying plainly rather than opening the wrong row.
    """
    from quill.core import notification_targets

    kind, target_id = notification_targets.parse(target)
    if kind != notification_targets.KIND_SHOW or not target_id:
        return (None, NOTHING_TO_OPEN)
    try:
        from quill.core.paths import app_data_dir
        from quill.core.podcasts.subscriptions import load_library

        show = load_library(app_data_dir()).find_show(target_id)
    except Exception:  # noqa: BLE001 - an unreadable library is a missing show
        return (None, _GONE)
    return (show, "") if show is not None else (None, _GONE)


_TRANSCRIPT_GONE = "That transcript is no longer available."
_RETRY_WHERE = "Open Progress in QUILL, QUILL Lite or QUILL Transcribe to try it again."


def open_transcription_notice(host: Any, target: str, *, source_app: str) -> bool:
    """Open a transcription or speech-model notice raised by another app.

    QUILL, QUILL Transcribe, QUILL Cast and Quill Radio share one notification
    file, so a transcript QUILL made is in Cast's list too (complete.md section
    7). Returns ``False`` when *target* is not one of these, so the caller's
    own door handles it; ``True`` once it has opened something or said why not.

    A finished transcript opens in the shared transcript reader, read-only, with
    Save As and Open in QUILL. A failed job or a model download opens Progress on its own row.
    """
    from quill.core import notification_targets as targets
    from quill.ui.ai_task_notify import open_target as open_ai_task

    if open_ai_task(host, target):  # an AI task notice, in any app's door (#2559)
        return True
    kind, value = targets.parse(target)
    say = _say(host)
    if kind == targets.KIND_TRANSCRIPT:
        identifier, job_id = targets.transcript_parts(target)
        path = _transcript_path(identifier)
        if path is None:
            say(_TRANSCRIPT_GONE)
            return True
        if source_app == "QUILL Cast" and callable(getattr(host, "_dictation_data_dir", None)):
            from quill.ui.recording_delivery import open_result

            if open_result(host, path, job_id=job_id):
                return True
        _open_reader(host, path, _job_name(job_id) or "Transcript", source_app)
        return True
    if kind == targets.KIND_TRANSCRIPTION_JOB:
        from quill.ui.transcription_notify import open_job_progress

        if open_job_progress(host, value, "transcription"):
            return True
        job = _job(value)
        name = _job_name(value) or "This recording"
        reason = str(getattr(job, "message", "") or "").strip()
        said = f"{name} was not transcribed."
        if reason:
            said += f" {reason.rstrip('.')}."
        say(f"{said} {_RETRY_WHERE}")
        return True
    if kind == targets.KIND_MODEL_DOWNLOAD:
        from quill.ui.transcription_notify import open_job_progress

        if not open_job_progress(host, value, "download"):
            say(NOTHING_TO_OPEN)
        return True
    return False


def _data_dir() -> Any:
    from quill.core.paths import app_data_dir

    return app_data_dir()


def _transcript_path(identifier: str) -> Any:
    if not identifier:
        return None
    path = _data_dir() / "dictation" / "transcripts" / f"{identifier}.txt"
    return path if path.is_file() else None


def _job(job_id: str) -> Any:
    if not job_id:
        return None
    try:
        from quill.core.windows_dictation.file_queue import TranscriptionQueue

        return TranscriptionQueue(_data_dir()).get(job_id)
    except Exception:  # noqa: BLE001 - an unreadable queue is a job we cannot name
        return None


def _job_name(job_id: str) -> str:
    from pathlib import Path

    source = str(getattr(_job(job_id), "source_path", "") or "")
    return Path(source).name if source else ""


def _open_reader(host: Any, path: Any, title: str, source_app: str) -> None:
    """The transcript in the shared reader: one line a paragraph, no player."""
    from quill.core.podcasts.transcripts import TranscriptCue
    from quill.core.transcription.reader_source import from_text
    from quill.ui.recording_delivery import read_saved_text
    from quill.ui.transcript_reader import TranscriptReader

    text = read_saved_text(path, _say(host))
    if text is None:
        return
    cues = [TranscriptCue(0, 0, line.strip()) for line in text.splitlines() if line.strip()]
    reader = TranscriptReader(
        getattr(host, "frame", None),
        title=title,
        cues=cues,
        session=from_text(text, title, path, automatic=True),
        announce=_say(host),
        show_modal_dialog=getattr(host, "_show_modal_dialog", None),
        source_app=source_app,
    )
    reader.show()


def open_in_radio(host: Any, target: str) -> None:
    """Quill Radio's door: Browse Stations, cursor on the show.

    The window is opened first and the reveal asked for afterwards, which is
    the order that works whether or not Browse Stations was already up --
    ``open_browse_stations`` answers ``None`` when it brought an existing
    window to the front rather than building a second one, and the dialog it
    kept is on the frame either way.
    """
    if open_transcription_notice(host, target, source_app="Quill Radio"):
        return
    say = _say(host)
    from quill.core import notification_targets

    kind, target_id = notification_targets.parse(target)
    if kind == notification_targets.KIND_STREAM:
        # A new-video notice (Notify Me About New Videos): Enter plays it.
        from quill.ui.radio import youtube_channel_alerts_ui

        if not youtube_channel_alerts_ui.open_stream_notice(host, target_id):
            say(NOTHING_TO_OPEN)
        return
    show, refusal = resolve_show(target)
    if show is None:
        say(refusal)
        return
    from quill.ui.radio import browse_reveal

    dialog = host.open_browse_stations() or getattr(host, "_radio_browse_dialog", None)
    if dialog is None or not browse_reveal.open_to_show(dialog, show.feed_url):
        # The branch can be switched off in Choose Browse Sources, and then
        # there is no row to land on however the window was opened.
        say(f"{show.title}. Turn on Subscriptions in Choose Browse Sources to open its row.")


def open_in_cast(host: Any, target: str) -> None:
    """QUILL Cast's door: its own library tree, cursor on the show.

    ``_reload_library_tree`` is the app's existing "put the cursor here"
    verb -- the same one Add a Podcast finishes with -- so a notification
    lands exactly where adding the show would have.
    """
    if open_transcription_notice(host, target, source_app="QUILL Cast"):
        return
    say = _say(host)
    show, refusal = resolve_show(target)
    if show is None:
        say(refusal)
        return
    reload_tree = getattr(host, "_reload_library_tree", None)
    if not callable(reload_tree):
        say(NOTHING_TO_OPEN)
        return
    reload_tree(keep_key=("show", show.id))
