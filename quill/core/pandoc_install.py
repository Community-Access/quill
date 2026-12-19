"""Optional on-demand Pandoc download (footprint unbundle, PRD 10.2.x).

Pandoc is QUILL's document-conversion engine (Word/ODT/EPUB/RTF import and
export). At ~220 MB unpacked it was the single largest bundled component, yet
core plain-text and Markdown editing never touches it — so it is now fetched on
demand the first time a conversion needs it, exactly like the offline speech
engine and OCR engine.

The source is the **official** ``jgm/pandoc`` GitHub release, pinned by version
and SHA-256 (SEC-6). QUILL downloads it over verified HTTPS, checks the digest,
and extracts ``pandoc.exe`` into a managed directory under the app data folder;
:func:`quill.core.external_tools.detect_tool` then finds it there without a
restart. HTTPS-only, blocked in Safe Mode, on an explicit user action only.
wx-free.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import zipfile
from collections.abc import Callable
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.paths import app_data_dir

ProgressCallback = Callable[[float, str], None]

# Pinned to the same official Pandoc Windows build the bundling path used, so
# the download is byte-for-byte the release asset. Keep this in sync with
# scripts/build_windows_distribution.py (PANDOC_PINNED_*).
PANDOC_VERSION = "3.10"
PANDOC_DOWNLOAD_URL = (
    "https://github.com/jgm/pandoc/releases/download/3.10/pandoc-3.10-windows-x86_64.zip"
)
PANDOC_DOWNLOAD_SHA256 = "bb808d00fd58762299d64582a9b4c3e4b106cd929e62c5f19bcdcb496f1e54ae"
#: Approximate download size, for the consent prompt (bytes).
PANDOC_DOWNLOAD_BYTES = 45_000_000
_DOWNLOAD_TIMEOUT_S = 1800.0


class PandocInstallError(CodedError):
    """Raised when the Pandoc download, verification, or extraction fails."""

    code = "QUILL-CONVERT-PANDOC-INSTALL"


def managed_pandoc_dir() -> Path:
    """The app-data directory the downloaded Pandoc is extracted into."""
    return app_data_dir() / "tools" / "pandoc"


def managed_pandoc_executable() -> Path | None:
    """The downloaded ``pandoc.exe`` if present in the managed dir, else None."""
    candidate = managed_pandoc_dir() / "pandoc.exe"
    return candidate if candidate.is_file() else None


def pandoc_install_supported() -> bool:
    """True where QUILL can fetch the managed Windows build (Windows only).

    On macOS/Linux users install Pandoc via their package manager and QUILL
    finds it on PATH; there is no managed download there.
    """
    import sys

    return sys.platform == "win32"


def install_pandoc(
    progress_fn: ProgressCallback | None = None,
    *,
    timeout_seconds: float = _DOWNLOAD_TIMEOUT_S,
) -> Path:
    """Download, verify, and extract Pandoc; return the managed ``pandoc.exe``.

    Raises :class:`PandocInstallError` on Safe Mode, unsupported platform,
    network failure, digest mismatch, or a zip without ``pandoc.exe``.
    """
    if os.environ.get("QUILL_SAFE_MODE") == "1":
        raise PandocInstallError("Downloading Pandoc is disabled in Safe Mode.")
    if not pandoc_install_supported():
        raise PandocInstallError(
            "The managed Pandoc download is Windows-only. On macOS install it "
            "with Homebrew (brew install pandoc); QUILL will find it on PATH."
        )
    from quill.core import release_assets

    fd, raw = tempfile.mkstemp(prefix="quill_pandoc_", suffix=".zip")
    os.close(fd)
    archive = Path(raw)
    try:
        try:
            release_assets.download_verified(
                PANDOC_DOWNLOAD_URL,
                archive,
                sha256=PANDOC_DOWNLOAD_SHA256,
                progress=progress_fn,
                timeout=timeout_seconds,
                label="Downloading Pandoc...",
            )
        except release_assets.ReleaseAssetError as exc:
            raise PandocInstallError(str(exc)) from exc
        executable = _extract_pandoc(archive, progress_fn)
    finally:
        archive.unlink(missing_ok=True)
    if progress_fn is not None:
        progress_fn(1.0, "Pandoc installed.")
    return executable


#: Ceilings for what one member, and the whole install, may unpack to. The
#: official build's pandoc.exe is about 220 MB; anything far past that is not
#: Pandoc, and is stopped while streaming rather than read into memory.
_MAX_MEMBER_BYTES = 512 * 1024 * 1024
_MAX_INSTALL_BYTES = 768 * 1024 * 1024
_CHUNK = 1024 * 1024


def _copy_bounded(src: object, out: object, budget: list[int], label: str) -> int:
    """Stream *src* to *out* in chunks, refusing past either ceiling."""
    written = 0
    while True:
        chunk = src.read(_CHUNK)  # type: ignore[attr-defined]
        if not chunk:
            return written
        written += len(chunk)
        budget[0] -= len(chunk)
        if written > _MAX_MEMBER_BYTES or budget[0] < 0:
            raise PandocInstallError(f"The Pandoc download is larger than expected ({label}).")
        out.write(chunk)  # type: ignore[attr-defined]


def _extract_pandoc(archive: Path, progress_fn: ProgressCallback | None) -> Path:
    """Extract ``pandoc.exe`` (and any DLLs beside it), then promote it whole.

    #4699 D106: members are streamed in bounded chunks (never read whole into
    memory) into a staging folder beside the managed one; only a staged
    ``pandoc.exe`` whose size matches the archive's record is promoted, by
    renaming the folder into place; the previous install is kept aside until
    then and put back if the promotion fails, so a failed or partial update
    never leaves QUILL without the Pandoc it had.
    """
    if progress_fn is not None:
        progress_fn(0.97, "Extracting Pandoc...")
    target = managed_pandoc_dir()
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".pandoc-staging-", dir=target.parent))
    try:
        with zipfile.ZipFile(archive) as zf:
            members = [i for i in zf.infolist() if not i.is_dir() and Path(i.filename).name]
            exe = [i for i in members if Path(i.filename).name.lower() == "pandoc.exe"]
            if len(exe) != 1:
                raise PandocInstallError("The downloaded archive did not contain one pandoc.exe.")
            budget = [_MAX_INSTALL_BYTES]
            for info in members:
                # The official zip nests files under pandoc-<version>/; flatten
                # the executable and any sibling runtime files.
                name = Path(info.filename).name
                lowered = name.lower()
                if lowered != "pandoc.exe" and not lowered.endswith(".dll"):
                    continue
                dest = staging / name
                if dest.exists():
                    raise PandocInstallError(f"The Pandoc download repeats {name}.")
                with zf.open(info) as src, dest.open("wb") as out:
                    written = _copy_bounded(src, out, budget, name)
                if written != info.file_size:
                    raise PandocInstallError(f"The Pandoc download's {name} is incomplete.")
        staged = staging / "pandoc.exe"
        if not staged.is_file() or staged.stat().st_size == 0:
            raise PandocInstallError("The downloaded archive did not contain pandoc.exe.")
        _promote(staging, target)
    except (OSError, zipfile.BadZipFile) as exc:
        raise PandocInstallError(f"Pandoc could not be installed: {exc}") from exc
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return target / "pandoc.exe"


def _promote(staging: Path, target: Path) -> None:
    """Swap *staging* in for *target*, restoring the old install on failure."""
    backup = target.with_name(f".pandoc-previous-{os.getpid()}")
    shutil.rmtree(backup, ignore_errors=True)
    had_previous = target.exists()
    if had_previous:
        os.replace(target, backup)
    try:
        os.replace(staging, target)
    except OSError:
        if had_previous:
            os.replace(backup, target)
        raise
    shutil.rmtree(backup, ignore_errors=True)


__all__ = [
    "PANDOC_DOWNLOAD_BYTES",
    "PANDOC_DOWNLOAD_SHA256",
    "PANDOC_DOWNLOAD_URL",
    "PANDOC_VERSION",
    "PandocInstallError",
    "install_pandoc",
    "managed_pandoc_dir",
    "managed_pandoc_executable",
    "pandoc_install_supported",
]
