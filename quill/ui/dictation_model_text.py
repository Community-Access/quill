"""Speech Models list status, details and consent text, including optional speaker models."""

from __future__ import annotations

from quill.core.windows_dictation import model_store, speed_check
from quill.core.windows_dictation.model_catalog_speakers import is_speaker_model, speaker_details
from quill.core.windows_dictation.model_types import TIER_MEANINGS, DownloadableModel, megabytes


def status(model: DownloadableModel) -> str:
    if model_store.installed(model):
        return "Downloaded"
    if model_store.remaining_bytes(model) < model.download_bytes:
        return "Partly downloaded; Download carries on"
    return "Suggested download" if model.suggested else "Not downloaded"


def details_text(model: DownloadableModel, check: speed_check.SpeedCheck | None) -> str:
    if is_speaker_model(model):
        return speaker_details(model, model_store.model_folder(model), status(model))
    verdict = speed_check.verdict(model, check)
    lines = [
        model.description,
        f"Good for: {model.good_for}",
        f"Tier: {TIER_MEANINGS[model.tier]}",
        f"Languages: {model.language_names}.",
        f"Download: {megabytes(model.download_bytes)}. On disk: {megabytes(model.disk_bytes)}.",
        f"Works best on: {model.works_best_on}",
        verdict or "Checking this computer's speed...",
        f"Accuracy: {model.accuracy}",
        f"Licence: {model.licence}, {model.licence_url}",
        f"Saved in: {model_store.model_folder(model)}",
        f"Status: {status(model)}.",
    ]
    return "\n".join(lines)


def confirmation(model: DownloadableModel, check: speed_check.SpeedCheck | None) -> str:
    """The question asked before anything is downloaded."""
    verdict = "" if is_speaker_model(model) else speed_check.verdict(model, check)
    return (
        f"Download {model.name}?\n\n"
        f"It comes from {model.source}: {megabytes(model.download_bytes)} to download, "
        f"{megabytes(model.disk_bytes)} on disk. It will be saved in "
        f"{model_store.model_folder(model)}. QUILL, QUILL Lite and QUILL Transcribe "
        "on this computer share it. When using these local models, your voice is "
        "never sent anywhere.\n\n"
        f"Licence: {model.licence} ({model.licence_url})." + (f"\n\n{verdict}" if verdict else "")
    )
