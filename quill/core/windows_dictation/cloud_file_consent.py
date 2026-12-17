"""Consent for one recording sent through the shared transcription queue.

A cloud job keeps a non-secret receipt for its provider's disclosure version,
engine, file identity, upload options and destination. A receipt prevents
accidental reuse after a settings, file or queue change. It is not a signature
or a credential. A manual retry always asks again. Dictation consent and a
successful service test never count as permission to send a recording.
"""

from __future__ import annotations

import hmac
import json
import math
from pathlib import Path
from typing import TYPE_CHECKING, Any

from quill.core.windows_dictation import cloud_files as cloud

if TYPE_CHECKING:
    from quill.core.transcription.recording_output import Episode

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


def _credential(model: str) -> str:
    provider = cloud.service_for_model(model)
    if provider is None or cloud.safe_mode_on():
        return ""
    if provider.id == cloud.OPENAI:
        from quill.core.windows_dictation.openai_models import load_key

        return load_key()
    try:
        return cloud._key_for(provider.id)
    except cloud.CloudFileError:
        return ""


def approval_scope(job: Any, *, credential: str | None = None) -> str:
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
    # A chapter receipt never authorises another range or the full recording.
    episode = getattr(getattr(job, "output", None), "episode", None)
    if episode is not None and episode.start_ms is not None:
        fields = (*fields, "chapter", episode.start_ms, episode.end_ms)
    # Bind this single job to the credential actually in use. Never persist
    # the key, even as a reusable account fingerprint. Pre-binding receipts
    # require fresh consent on Retry.
    key = _credential(job.model) if credential is None else credential
    if not key:
        return ""
    return hmac.digest(key.encode(), json.dumps(fields).encode(), "sha256").hex()


def can_send(stored: Any, job: Any) -> bool:
    """Check both the claimed durable row and the actual in-memory request."""
    if stored.cloud_approved is not True or not stored.cloud_scope:
        return False
    credential = _credential(job.model)
    return bool(
        credential
        and stored.cloud_scope == approval_scope(job, credential=credential)
        and stored.cloud_scope == approval_scope(stored.file_job(), credential=credential)
    )


def source_identity(path: Path) -> tuple[int, ...]:
    """Identify the file whose header was read, including a replacement at the same path."""
    try:
        info = path.stat()
    except OSError:
        return ()
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns)


def recording_seconds(episode: Episode | None, measured: float) -> float:
    """The selected range only. Zero means unknown, never a zero bill."""
    seconds = measured if math.isfinite(measured) and measured > 0 else 0.0
    if episode is None or episode.start_ms is None:
        return seconds
    start = episode.start_ms / 1000
    if episode.end_ms:
        end = episode.end_ms / 1000
        return max(0.0, (min(end, seconds) if seconds else end) - start)
    return max(0.0, seconds - start)


def estimate(model: str, seconds: float) -> str:
    """Price the exact model from the local catalogue, without a provider request."""
    if not math.isfinite(seconds) or seconds <= 0:
        return "Cost estimate unavailable because the duration is unknown. Charges may apply."
    price = cloud.cost_clause(model, seconds)
    if not price:
        return "Cost estimate unavailable because the rate is unknown. Charges may apply."
    return f"Estimated cost (USD): {price}; actual charges may differ."


def question(job: Any, *, measured_seconds: float = 0.0) -> tuple[str, str]:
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
    lines.append(estimate(job.model, recording_seconds(episode, measured_seconds)))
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
