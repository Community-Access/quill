"""Download, verify, locate and remove QUILL Scan's optional OCR models.

The large PP-OCR files are never fetched at launch and never downloaded
silently.  A user starts the transfer in OCR Preferences after reading the
source, size, licence and local destination.  Every file is pinned to an
immutable revision and SHA-256; cancelled partials resume on the next request.

wx-free and strict-typed.
"""

from __future__ import annotations

import hashlib
import os
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.error_codes import CodedError
from quill.io.scanning.models import ModelAsset, ModelSpec, model

__all__ = [
    "DOWNLOADS_VARIABLE",
    "ModelDownloadError",
    "download",
    "free_space_problem",
    "installed",
    "model_file",
    "model_folder",
    "models_root",
    "remaining_bytes",
    "remove",
]

DOWNLOADS_VARIABLE = "QUILL_SCAN_OCR_MODELS"
_SPARE_BYTES = 250 * 1024 * 1024
Progress = Callable[[float, str], None]


class ModelDownloadError(CodedError):
    """An optional OCR model could not be downloaded, checked or removed."""

    code = "QUILL-IO-SCAN-OCR-MODEL"


def models_root() -> Path:
    """The optional OCR model folder, portable when QUILL Scan is portable."""
    override = os.environ.get(DOWNLOADS_VARIABLE, "").strip()
    if override:
        return Path(override).expanduser()
    try:
        from quill.core.paths import portable_bundle_root

        bundle = portable_bundle_root()
    except Exception:  # noqa: BLE001 - an installed copy has no portable root
        bundle = None
    if bundle is not None:
        return bundle / "data" / "scan" / "ocr-models"
    local = os.environ.get("LOCALAPPDATA", "").strip()
    base = Path(local) if local else Path.home() / ".quillville"
    return base / "QuillVille" / "Scan" / "ocr-models"


def model_folder(spec_or_id: ModelSpec | str) -> Path:
    spec = spec_or_id if isinstance(spec_or_id, ModelSpec) else model(spec_or_id)
    if spec is None:
        raise ModelDownloadError("That OCR model is not in the QUILL Scan catalogue.")
    return models_root() / spec.id


def model_file(spec_or_id: ModelSpec | str, name: str) -> Path:
    return model_folder(spec_or_id) / name


def installed(spec_or_id: ModelSpec | str) -> bool:
    """True when every pinned optional file exists at its exact expected size."""
    spec = spec_or_id if isinstance(spec_or_id, ModelSpec) else model(spec_or_id)
    if spec is None or not spec.assets:
        return False
    folder = model_folder(spec)
    try:
        return all((folder / item.name).stat().st_size == item.size for item in spec.assets)
    except OSError:
        return False


def remaining_bytes(spec: ModelSpec) -> int:
    folder = model_folder(spec)
    remaining = 0
    for item in spec.assets:
        final = folder / item.name
        if final.is_file() and final.stat().st_size == item.size:
            continue
        part = folder / f"{item.name}.part"
        have = part.stat().st_size if part.is_file() else 0
        remaining += max(0, item.size - have)
    return remaining


def _existing_ancestor(path: Path) -> Path:
    for candidate in (path, *path.parents):
        if candidate.exists():
            return candidate
    return path


def free_space_problem(spec: ModelSpec, *, usage: Callable[[Path], Any] | None = None) -> str:
    measure = usage or shutil.disk_usage
    root = models_root()
    try:
        free = int(measure(_existing_ancestor(root)).free)
    except OSError:
        return ""
    needed = remaining_bytes(spec) + _SPARE_BYTES
    if free >= needed:
        return ""
    from quill.io.scanning.models import pretty_bytes

    return (
        f"There is not enough free space for {spec.name}. The model needs about "
        f"{pretty_bytes(needed)}, and only {pretty_bytes(free)} is free on the drive "
        f"containing {root}. Free some space, then try again."
    )


def _valid_existing_file(path: Path, item: ModelAsset) -> bool:
    if not path.is_file() or path.stat().st_size != item.size:
        return False
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest().lower() == item.sha256.lower()


def download(
    spec_or_id: ModelSpec | str,
    *,
    progress: Progress | None = None,
    should_cancel: Callable[[], bool] | None = None,
    fetch: Callable[..., Path] | None = None,
) -> Path:
    """Download every missing asset, keeping resumable partials.

    *fetch* is a test seam for :func:`quill.core.release_assets.download_verified`.
    Network access is disabled in Safe Mode by that shared helper.
    """
    from quill.core.release_assets import DownloadCancelled, ReleaseAssetError, download_verified

    spec = spec_or_id if isinstance(spec_or_id, ModelSpec) else model(spec_or_id)
    if spec is None or not spec.assets:
        raise ModelDownloadError("That OCR engine is not a downloadable model.")
    folder = model_folder(spec)
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ModelDownloadError(f"The OCR models folder could not be created: {exc}") from exc

    fetch_file = fetch or download_verified
    total = max(1, spec.download_bytes)
    done = 0
    for item in spec.assets:
        final = folder / item.name
        if final.is_file() and _valid_existing_file(final, item):
            done += item.size
            continue
        if final.exists():
            final.unlink(missing_ok=True)
        partial = folder / f"{item.name}.part"
        offset = done

        def each(
            fraction: float,
            message: str,
            *,
            item_size: int = item.size,
            item_offset: int = offset,
        ) -> None:
            if progress is not None:
                progress(min(0.999, (item_offset + fraction * item_size) / total), message)

        try:
            fetch_file(
                item.url,
                final,
                sha256=item.sha256,
                progress=each,
                should_cancel=should_cancel,
                label=f"Downloading {spec.name}: {item.name}",
                partial=partial,
            )
        except DownloadCancelled:
            raise
        except ReleaseAssetError as exc:
            if "Safe Mode" in str(exc):
                raise ModelDownloadError(
                    "Downloading OCR models is turned off in Safe Mode."
                ) from exc
            if "Checksum" in str(exc):
                raise ModelDownloadError(
                    f"{spec.name} did not download correctly. A file failed its pinned "
                    "checksum and was discarded. Try again; if it keeps happening, "
                    "QUILL Scan needs an update."
                ) from exc
            raise ModelDownloadError(
                f"{spec.name} could not be downloaded. Check the internet connection "
                "and try again; files that arrived correctly are kept."
            ) from exc
        done += item.size
    if progress is not None:
        progress(1.0, f"{spec.name} is ready.")
    return folder


def remove(spec_or_id: ModelSpec | str) -> None:
    spec = spec_or_id if isinstance(spec_or_id, ModelSpec) else model(spec_or_id)
    if spec is None or not spec.assets:
        return
    folder = model_folder(spec)
    if not folder.exists():
        return
    try:
        shutil.rmtree(folder)
    except OSError as exc:
        raise ModelDownloadError(
            f"{spec.name} could not be removed, probably because recognition is using it. "
            "Choose another OCR model, close and reopen QUILL Scan, then try Remove again."
        ) from exc
