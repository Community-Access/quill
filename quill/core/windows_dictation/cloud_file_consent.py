"""Consent for one recording sent through the shared transcription queue.

A cloud job keeps a non-secret receipt for its provider's disclosure version,
engine, file identity, upload options and destination. A receipt prevents
accidental reuse after a settings, file or queue change. It is not a signature
or a credential. A manual retry always asks again. Dictation consent and a
successful service test never count as permission to send a recording.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from quill.core.windows_dictation import cloud_files as cloud

__all__ = ["approval_scope", "can_send", "question", "terms_for", "unavailable"]


def terms_for(model: str, keywords: tuple[str, ...]) -> tuple[str, ...]:
    """Keep only vocabulary the chosen service accepts."""
    if model == cloud.GEMINI_MODEL:
        return keywords[:1000]
    if model == cloud.AZURE_MAI_MODEL:
        return keywords[:200]
    if model == "openai:gpt-transcribe":
        from quill.core.windows_dictation.openai_transcribe import keywords_for

        return tuple(keywords_for(keywords))
    return ()


def unavailable(model: str) -> str:
    """Check the exact recording model and current account before a request."""
    if cloud.safe_mode_on():
        return cloud.SAFE_MODE_SENTENCE
    found = cloud.service_for_model(model)
    if found is None or not cloud.supported_model(model):
        return "That cloud model is unavailable. Choose another speech model."
    if found.id == cloud.OPENAI and not cloud.openai_switched_off():
        from quill.core.windows_dictation.openai_models import cloud_problem

        return cloud_problem()
    if found.id != cloud.OPENAI and cloud.service_state(found.id).offered:
        return ""
    return f"Open Set Up Cloud Transcription and save your {found.name} key first."


def _destination(model: str) -> str:
    if model in (cloud.AZURE_MAI_MODEL, cloud.AZURE_FAST_MODEL):
        return cloud._azure_location()
    return ""


def approval_scope(job: Any) -> str:
    """A changed or missing recording cannot silently inherit an old Yes."""
    found = cloud.service_for_model(job.model)
    if found is None or not cloud.supported_model(job.model):
        return ""
    try:
        path = Path(job.path).resolve(strict=True)
        info = path.stat()
    except (OSError, ValueError, RuntimeError):
        return ""
    fields: tuple[object, ...] = (
        found.id,
        found.consent_version,
        job.model,
        _destination(job.model),
        str(path),
        info.st_size,
        info.st_mtime_ns,
        info.st_ino,
        job.language,
        job.find_speakers,
        tuple(job.keywords),
    )
    # Old whole-recording receipts stay valid. A chapter receipt cannot
    # authorise an altered range or the complete file, even on recovery.
    episode = getattr(getattr(job, "output", None), "episode", None)
    if episode is not None and episode.start_ms is not None:
        fields = (*fields, "chapter", episode.start_ms, episode.end_ms)
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()


def can_send(stored: Any, job: Any) -> bool:
    """Check both the claimed durable row and the actual in-memory request."""
    return (
        stored.cloud_approved is True
        and bool(stored.cloud_scope)
        and stored.cloud_scope == approval_scope(job)
        and stored.cloud_scope == approval_scope(stored.file_job())
    )


def question(job: Any) -> tuple[str, str]:
    """The actual destination, file, optional vocabulary and price, before Yes."""
    title, text = cloud.consent_for(job.model)
    found = cloud.service_for_model(job.model)
    if found is None or not text:
        return "", ""
    where = _destination(job.model)
    target = cloud.engine_name(job.model) + (f" in {where}" if where else "")
    lines = [f"{Path(job.path).name} will go to {target}."]
    episode = getattr(getattr(job, "output", None), "episode", None)
    if episode is not None and episode.start_ms is not None:
        end = f"{episode.end_ms / 1000:g} seconds" if episode.end_ms else "the end"
        lines = [
            f"Only the chapter from {episode.start_ms / 1000:g} seconds to {end} "
            f"of {Path(job.path).name} will go to {target}."
        ]
    if job.keywords:
        lines.append(
            f"Up to {len(job.keywords)} entries from My Words and Phrases will go with it."
        )
    if job.find_speakers and found.id != cloud.OPENAI:
        lines.append("The service will also label speakers.")
    if found.id == cloud.OPENAI:
        lines.append(found.price)
    lines.append("If interrupted, this job may resume after you restart the app.")
    return title, " ".join(lines) + "\n\n" + text
