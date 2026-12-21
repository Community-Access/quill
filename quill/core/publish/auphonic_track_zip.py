"""Unpacking the zip of processed tracks Auphonic can return (#2200 PR 4).

A multitrack production may be asked for ``{"format": "tracks", "ending":
"flac.zip"}``: one zip holding every processed track. UNVERIFIED: the format
and ending names come from Auphonic's multitrack page through a summarising
reader (2026-12-21), not from a live production.

The zip arrives through the ordinary result download (``.part`` file, never
overwriting, Auphonic's own host only). This module then unpacks it **beside the
final mix** into a new folder, never into an existing one, through the family's
one contained extractor (:func:`quill.core.safe_paths.safe_extract_zip`): it
refuses a member that would land outside the folder (``..``, absolute paths,
drive or device names, links), a member count above :data:`MAX_TRACK_FILES`,
a declared size above :data:`MAX_TRACK_BYTES` and an unsafe compression ratio,
all before a single byte is written. Whatever goes wrong becomes one
:class:`AuphonicTrackZipError` with a sentence a person can read; the zip is
left as downloaded and a half-unpacked folder is removed.
"""

from __future__ import annotations

import zipfile
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.safe_paths import UnsafeArchiveError, remove_tree_quietly, safe_extract_zip

#: A mix of this many tracks is far past anything a production holds.
MAX_TRACK_FILES = 64
#: The most the unpacked tracks may add up to (uncompressed, as the zip declares).
MAX_TRACK_BYTES = 8 * 1024 * 1024 * 1024


class AuphonicTrackZipError(CodedError):
    """The zip of processed tracks could not be unpacked safely."""

    code = "QUILL-PUBLISH-AUPHONIC-TRACKZIP"


def is_tracks_zip(path: Path) -> bool:
    """True for a downloaded tracks zip (by its extension)."""
    return path.suffix.lower() == ".zip"


def tracks_folder_name(zip_path: Path) -> str:
    """``"Title tracks"`` from ``Title.flac.zip`` (never empty)."""
    base = zip_path.name
    if base.lower().endswith(".zip"):
        base = base[:-4]
    stem = Path(base).stem if "." in base else base
    return f"{stem.strip() or 'Mix'} tracks"


def _unused_dir(folder: Path, name: str) -> Path:
    candidate = folder / name
    number = 2
    while candidate.exists():
        candidate = folder / f"{name} ({number})"
        number += 1
        if number > 10_000:
            raise AuphonicTrackZipError(f"Too many folders called {name} in {folder}.")
    return candidate


def unpack_tracks(zip_path: Path) -> tuple[Path, list[Path]]:
    """Unpack *zip_path* into a new folder beside it; ``(folder, files)``.

    The zip is deleted only after every file is out, so a failure never costs
    the person the download. Raises :class:`AuphonicTrackZipError`.
    """
    target = _unused_dir(zip_path.parent, tracks_folder_name(zip_path))
    try:
        with zipfile.ZipFile(zip_path) as archive:
            files = safe_extract_zip(
                archive,
                target,
                max_files=MAX_TRACK_FILES,
                max_total=MAX_TRACK_BYTES,
            )
    except UnsafeArchiveError as error:
        remove_tree_quietly(target)
        raise AuphonicTrackZipError(
            f"{zip_path.name} was not unpacked because it is not safe to: "
            f"{Exception.__str__(error)}"
        ) from error
    except (zipfile.BadZipFile, OSError, ValueError, EOFError) as error:
        remove_tree_quietly(target)
        raise AuphonicTrackZipError(
            f"{zip_path.name} could not be unpacked: {error or type(error).__name__}."
        ) from error
    if not files:
        remove_tree_quietly(target)
        raise AuphonicTrackZipError(f"{zip_path.name} holds no files.")
    try:
        zip_path.unlink()
    except OSError:
        pass  # the tracks are out; a leftover zip is only clutter
    return target, files
