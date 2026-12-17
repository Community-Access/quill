"""Speech Models list status, details and consent text, including optional speaker models."""

from __future__ import annotations

from quill.core.windows_dictation import model_store, speed_check
from quill.core.windows_dictation.model_catalog_speakers import (
    is_retired,
    is_speaker_model,
    speaker_details,
)
from quill.core.windows_dictation.model_types import TIER_MEANINGS, DownloadableModel, megabytes


def runtime_name(model: DownloadableModel) -> str:
    """The library *model* needs that may still have to come with it, or "":
    onnxruntime for the newer speaker model, ctranslate2 for Whisper with names."""
    from quill.core.windows_dictation.hinted_engine import HINTED_KIND
    from quill.core.windows_dictation.model_catalog_speakers import SPEAKER_FINDING_NEMOTRON

    if model.id == SPEAKER_FINDING_NEMOTRON.id:
        return "onnxruntime"
    return "ctranslate2" if model.kind == HINTED_KIND else ""


def needs_runtime(model: DownloadableModel) -> bool:
    """Whether *model*'s library still has to come with it (:func:`runtime_name`)."""
    name = runtime_name(model)
    if name == "onnxruntime":
        from quill.core.speech.onnxruntime_pack import onnxruntime_available

        return not onnxruntime_available()
    if name == "ctranslate2":
        from quill.core.speech.ctranslate2_pack import ctranslate2_available

        return not ctranslate2_available()
    return False


def runtime_bytes(model: DownloadableModel | None = None) -> int:
    """The library's download for this Python: onnxruntime (about 17 MB) unless
    *model* is Whisper with names, whose ctranslate2 is about 19 MB."""
    if model is not None and runtime_name(model) == "ctranslate2":
        from quill.core.speech.ctranslate2_pack import wheel_for_this_python as ct2_wheel

        found = ct2_wheel()
        return found.size if found is not None else 19_500_000
    from quill.core.speech.onnxruntime_pack import wheel_for_this_python

    wheel = wheel_for_this_python()
    return wheel.size if wheel is not None else 17_000_000


def download_bytes(model: DownloadableModel) -> int:
    """What Download fetches: the files, and the library where it comes too."""
    return model.download_bytes + (runtime_bytes(model) if needs_runtime(model) else 0)


def complete(model: DownloadableModel) -> bool:
    """Ready to use: every file here, and for the newer speaker model its onnxruntime."""
    return model_store.installed(model) and not needs_runtime(model)


def present_bytes(model: DownloadableModel) -> int:
    """How much of *model* is on this computer, whole or in part."""
    return max(0, model.download_bytes - model_store.remaining_bytes(model))


def speaker_rows() -> list[DownloadableModel]:
    """Speech Models' speaker rows: Nemotron always, and the retired earlier pair
    only on a computer that has some of it, so it can be removed (and only
    removed: it is never downloaded or used again)."""
    from quill.core.windows_dictation.model_catalog_speakers import (
        EARLIER_SPEAKER_FINDING,
        SPEAKER_FINDING_NEMOTRON,
    )

    has_old = present_bytes(EARLIER_SPEAKER_FINDING) > 0
    return [SPEAKER_FINDING_NEMOTRON, *([EARLIER_SPEAKER_FINDING] if has_old else [])]


def row_text(row: DownloadableModel) -> str:
    """One Speech Models list row: name, what it is for, size and status."""
    if is_speaker_model(row):
        size = megabytes(download_bytes(row))
        return f"{row.name}: {row.good_for} {size}. {status(row)}."
    return f"{row.name}, {row.tier}: {row.good_for} {megabytes(row.download_bytes)}. {status(row)}."


def status(model: DownloadableModel) -> str:
    if is_retired(model):
        return "Downloaded, not used" if present_bytes(model) else "Removed"
    if model_store.installed(model):
        if needs_runtime(model):
            return f"Partly downloaded; Download adds {runtime_name(model)}"
        return "Downloaded"
    if model_store.remaining_bytes(model) < model.download_bytes:
        return "Partly downloaded; Download carries on"
    return "Suggested download" if model.suggested else "Not downloaded"


def details_text(
    model: DownloadableModel, check: speed_check.SpeedCheck | None, *, checking: bool = True
) -> str:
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
        verdict
        or ("Checking this computer's speed..." if checking else "No speed check available."),
        f"Accuracy: {model.accuracy}",
        f"Source: {model.source}. {model.source_url}",
        f"Licence: {model.licence}, {model.licence_url}",
        f"Saved in: {model_store.model_folder(model)}",
        f"Status: {status(model)}.",
    ]
    return "\n".join(lines)


def confirmation(model: DownloadableModel, check: speed_check.SpeedCheck | None) -> str:
    """The question asked before anything is downloaded. Where a library comes
    with the model (onnxruntime, ctranslate2), its source, size and licence are
    named too: that is consent to a second download source."""
    verdict = "" if is_speaker_model(model) else speed_check.verdict(model, check)
    runtime = (
        f"\n\nIt also needs {runtime_name(model)}, the library that runs the model: about "
        f"{megabytes(runtime_bytes(model))} from PyPI (pypi.org, Python's package site), "
        "MIT licence, downloaded with it."
        if needs_runtime(model)
        else ""
    )
    return (
        f"Download {model.name}?\n\n"
        f"It comes from {model.source}: {megabytes(download_bytes(model))} to download, "
        f"{megabytes(model.disk_bytes)} on disk. It will be saved in "
        f"{model_store.model_folder(model)}. QUILL apps using this folder share "
        "the download. The recording is never sent anywhere.\n\n"
        f"Licence: {model.licence} ({model.licence_url})."
        + runtime
        + (f"\n\n{verdict}" if verdict else "")
    )
