"""Opt-in local Phonon packs shared by Speech Hub and Studio.

The same verified downloader as Piper supplies the files. Only QUILL knows
where to fetch them. ptts always receives a complete local directory.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
from collections.abc import Callable
from pathlib import Path

from quill.core import download, file_lock
from quill.core.error_codes import CodedError
from quill.core.release_assets import DownloadCancelled
from quill.core.speech import phonon_tts

PACK_ID = "phonon-31m-en"
PACK_NAME = "Phonon English"
PACK_BYTES = 75_000_000  # approximate, for the offer and the progress gauge
_MODEL = "gradium/phonon-31m-en/resolve/8c64b55ec301728e2d1695bfea87a08a267d0c2d"
_VOICES = "gradium/phonon-voices/resolve/da6c9ec0d47be8df5c87c730a3aa97187f3229c3"
_MODEL_FILES = frozenset({
    "model.q8.gguf",
    "default-voice.safetensors",
    "tokenizer.json",
    "config.json",
    "README.md",
})
_MANIFEST = "phonon_model_pins.json"
Progress = Callable[[int, str, int], None]


class PackDownloadError(CodedError):
    """A user-facing error without signed addresses or HTTP bodies."""

    code = "QUILL-SPEECH-PHONON-DOWNLOAD"


def pack_dir() -> Path:
    from quill.core.paths import app_data_dir

    return app_data_dir() / "phonon-models" / "en"


def downloading() -> bool:
    """Share state with the other apps, including a paused download."""
    from quill.core.model_download_work import downloading as active

    return active(PACK_ID)


def _manifest_path() -> Path:
    # Wheel or frozen runtime, then the single source copy in a checkout.
    root = Path(__file__).resolve()
    packaged = root.parents[2] / "data" / _MANIFEST
    if packaged.is_file():
        return packaged
    return root.parents[3] / "scripts" / _MANIFEST


def _pins() -> dict[str, str]:
    try:
        value = json.loads(_manifest_path().read_text(encoding="utf-8"))
        models, voices = value["model"], value["voices"]
        if not isinstance(models, dict) or set(models) != _MODEL_FILES:
            raise ValueError("model list")
        if (
            not isinstance(voices, dict)
            or len(voices) != 37
            or not all(re.fullmatch(r"voices/[a-zA-Z0-9_-]+\.safetensors", name) for name in voices)
        ):
            raise ValueError("voice list")
        files = {**models, "voices.jsonl": value["voices.jsonl"], **voices}
        if not all(re.fullmatch("[0-9a-f]{64}", digest) for digest in files.values()):
            raise ValueError("hash list")
        return files
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise PackDownloadError(
            "The Phonon download list is missing or damaged. Repair the app and try again."
        ) from exc


def _catalogue(stage: Path, pins: dict[str, str]) -> None:
    """Keep only English entries after verifying the entire upstream catalogue."""
    catalogue = stage / "voices.jsonl"
    names = {name for name in pins if name.startswith("voices/")}
    selected: dict[str, str] = {}
    try:
        for line in catalogue.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            entry = json.loads(line)
            name = entry["filename"]
            if name in names:
                if name in selected or not str(entry["name"]).strip():
                    raise ValueError("duplicate or empty entry")
                selected[name] = line
        if selected.keys() != names:
            raise ValueError("incomplete catalogue")
    except (ValueError, TypeError, KeyError) as exc:
        raise PackDownloadError(
            "The Phonon voice list is incomplete. Nothing was installed. Choose Retry in Progress."
        ) from exc
    catalogue.write_bytes(("\n".join(selected.values()) + "\n").encode("utf-8"))


def _fetch(stage: Path, progress: Progress, cancelled: Callable[[], bool]) -> None:
    pins = _pins()
    completed = 0
    for index, (name, digest) in enumerate(pins.items(), 1):
        if cancelled():
            raise DownloadCancelled("Download stopped.")
        prefix = _MODEL if name in _MODEL_FILES else _VOICES
        dest = stage / ("MODEL-CARD.md" if name == "README.md" else name)
        progress(completed, name, index)

        def report(
            done: int, _total: int, *, base: int = completed, file: str = name, number: int = index
        ) -> None:
            if cancelled():
                raise DownloadCancelled("Download stopped.")
            progress(base + done, file, number)

        try:
            download.download_to_file(
                f"https://huggingface.co/{prefix}/{name}",
                dest,
                sha256=digest,
                max_bytes=80_000_000 if name.endswith(".gguf") else 8_000_000,
                timeout=30,
                progress=report,
            )
        except download.DownloadDigestMismatch as exc:
            raise PackDownloadError(
                "A Phonon file failed its integrity check and was deleted. "
                "Choose Retry in Progress to download a fresh copy."
            ) from exc
        except download.DownloadError as exc:
            raise PackDownloadError(
                "Phonon could not download. Check your connection and choose Retry in Progress."
            ) from exc
        completed += dest.stat().st_size
    _catalogue(stage, pins)


def _publish(stage: Path, dest: Path) -> None:
    """Keep any existing incomplete folder intact, even on rename failure."""
    if not dest.exists():
        stage.replace(dest)
        return
    if not dest.is_dir() or dest.is_symlink():
        raise OSError("Unsafe Phonon folder")
    recovery = dest.with_name(f"{dest.name}.incomplete-{stage.name}")
    dest.rename(recovery)
    try:
        stage.replace(dest)
    except OSError:
        recovery.rename(dest)
        raise


def refusal() -> str:
    """Guard both the offer and the worker. Do not import the native engine here."""
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        return "Downloading Phonon is turned off in Safe Mode."
    if not phonon_tts.cpu_supported():
        return phonon_tts.unavailable_message("cpu")
    if not phonon_tts.ptts_importable():
        return phonon_tts.unavailable_message("engine")
    return ""


def download_pack(*, progress: Progress, cancelled: Callable[[], bool]) -> Path:
    """Called only for an approved English download. Retry uses a fresh staging area."""
    existing = phonon_tts.default_phonon_model_dir()
    if existing is not None:
        return existing
    if problem := refusal():
        raise PackDownloadError(problem)
    destination = pack_dir()
    try:
        with file_lock.guarded_write(destination, require_lock=True, timeout_s=0.2):
            existing = phonon_tts.default_phonon_model_dir()
            if existing is not None:
                return existing
            if shutil.disk_usage(destination.parent).free < 100_000_000:
                raise PackDownloadError(
                    "Phonon needs 100 MB of free space to download. Free some space and retry."
                )
            stage = Path(tempfile.mkdtemp(prefix=".phonon-", dir=destination.parent))
            try:
                _fetch(stage, progress, cancelled)
                if cancelled():
                    raise DownloadCancelled("Download stopped.")
                _publish(stage, destination)
            finally:
                shutil.rmtree(stage, ignore_errors=True)
    except TimeoutError as exc:
        raise PackDownloadError(
            "Phonon is already downloading. Open Progress to follow it."
        ) from exc
    except OSError as exc:
        raise PackDownloadError(
            "Could not save the Phonon voices. Check free space and folder access, then retry."
        ) from exc
    return destination
