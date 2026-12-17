"""Build the durable, non-secret record for one transcription request."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from quill.core.windows_dictation.file_queue import TranscriptionJob


def stored_job(
    job: Any,
    host: Any,
    *,
    batch: str,
    cloud_approved: bool,
    cloud_scope: str = "",
) -> TranscriptionJob:
    output = getattr(job, "output", None)
    return TranscriptionJob(
        destination=getattr(job, "destination", "new"),
        output=output.to_mapping() if output else {},
        app=host._dictation_app_name(),  # type: ignore[attr-defined]
        source_path=str(Path(job.path).resolve()),
        model=str(job.model),
        language=str(job.language),
        timestamps=bool(job.timestamps),
        obey_commands=bool(job.obey_commands),
        remove_fillers=bool(job.remove_fillers),
        dash=str(job.dash),
        translate=bool(job.translate),
        keywords=[str(word) for word in job.keywords],
        hint=str(getattr(job, "hint", "") or ""),
        find_speakers=bool(getattr(job, "find_speakers", False)),
        speaker_count=getattr(job, "speaker_count", 0),
        cloud_approved=cloud_approved is True and bool(cloud_scope),
        cloud_scope=cloud_scope,
        batch=batch,
    )


def ask_to_send(
    host: Any, job: Any, *, measured_seconds: float = 0.0, source: tuple[int, ...] = ()
) -> str:
    """On the UI thread, confirm this exact request. An empty answer cancels."""
    import wx

    from quill.core.windows_dictation import cloud_file_consent as consent
    from quill.core.windows_dictation.cloud_files import SAFE_MODE_SENTENCE
    from quill.ui.dialog_contract import show_message_box
    from quill.ui.transcription_queue_host import safe_mode

    problem = SAFE_MODE_SENTENCE if safe_mode(host) else consent.unavailable(job.model)
    if problem:
        host._dictation_say(problem)
        return ""
    scope = consent.approval_scope(job)
    if not scope:
        host._dictation_say("Choose an available recording in Transcribe a Recording.")
        return ""
    if source and source != consent.source_identity(Path(job.path)):
        host._dictation_say("The recording changed. Select it again to confirm the new estimate.")
        return ""
    title, text = consent.question(job, measured_seconds=measured_seconds)
    parent = getattr(host, "_dictation_parent", lambda: None)()
    if (
        not text
        or show_message_box(text, title, wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION, parent)
        != wx.YES
    ):
        return ""
    if safe_mode(host) or consent.unavailable(job.model) or scope != consent.approval_scope(job):
        host._dictation_say("The recording or cloud account changed. Choose it again to confirm.")
        return ""
    return scope


__all__ = ["ask_to_send", "stored_job"]
