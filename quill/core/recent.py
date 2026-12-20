from __future__ import annotations

import os
import sys
from pathlib import Path

from quill.core.paths import app_data_dir
from quill.core.storage import read_json, write_json_atomic

# Win32 GetDriveType return code for a fixed/internal drive.
_DRIVE_FIXED = 3


def recent_path() -> Path:
    return app_data_dir() / "recent.json"


def load_recent_files() -> list[Path]:
    raw = read_json(recent_path(), default=[])
    if not isinstance(raw, list):
        return []
    results: list[Path] = []
    for item in raw:
        if isinstance(item, str):
            results.append(Path(item))
    return results


def save_recent_files(paths: list[Path]) -> None:
    write_json_atomic(recent_path(), [str(entry) for entry in paths], base=app_data_dir())


def path_key(path: Path | str) -> str:
    """A comparison key for a remembered path that never touches the disk.

    ``Path.resolve()`` asks the file system (on Windows,
    GetFinalPathNameByHandle) and on an offline share or a mapped drive off
    the VPN that waits for the SMB timeout -- tens of seconds -- per entry
    (#2996). Case and separators are folded and ``..`` collapsed instead, the
    way ``recent_documents.same_file`` compares, which is what a list of
    remembered paths needs.
    """
    return os.path.normcase(os.path.normpath(os.path.abspath(str(path))))


def _absolute(path: Path) -> Path:
    """*path* made absolute and normalised without asking the file system."""
    return Path(os.path.normpath(os.path.abspath(str(path))))


def dedupe_prepend(new: Path, existing: list[Path], limit: int) -> list[Path]:
    """*new* first, then *existing* without it, capped at *limit* -- no disk access."""
    normalized = _absolute(new)
    key = path_key(normalized)
    deduped = [entry for entry in existing if path_key(entry) != key]
    return [normalized, *deduped][:limit]


def add_recent_file(path: Path, limit: int) -> list[Path]:
    updated = dedupe_prepend(path, load_recent_files(), limit)
    save_recent_files(updated)
    return updated


def clear_recent_files() -> None:
    save_recent_files([])


# Pinned recent documents (quill.core.recent_documents): a separate file rather
# than a change of recent.json's shape, so an older QUILL reading recent.json
# still finds the plain list it expects. Written through _save_path_list, the
# same reviewed cache-class site as the Audio Studio lists.
def _pinned_path() -> Path:
    return app_data_dir() / "recent-pinned.json"


def load_pinned_recent_files() -> list[str]:
    return [str(entry) for entry in _load_path_list(_pinned_path())]


def save_pinned_recent_files(paths: list[str]) -> None:
    _save_path_list(_pinned_path(), [Path(entry) for entry in paths])


# --- Audio Studio MRU lists ---------------------------------------------
# Two parallel MRU lists (audio source folders + audiobooks) used by the
# wizard's source pages and the edit journey's EditSourcePage ComboBox.
# Each list prepends, dedupes, caps at 10, and persists via the same
# read_json / write_json_atomic pattern as the document MRU.
#
# Two short, parallel MRU lists share the same store-on-disk discipline as
# ``recent.json`` so they survive across sessions. They are deliberately
# separate files (not folded into recent.json) because the Audio Studio does
# not depend on the document MRU: a folder MRU and a finished-book MRU are
# both independent of "files I just opened." Both lists cap at ten entries.


def _audio_source_folders_path() -> Path:
    return app_data_dir() / "audio-studio-recent-source-folders.json"


def _audiobook_files_path() -> Path:
    return app_data_dir() / "audio-studio-recent-audiobooks.json"


def _load_path_list(store: Path) -> list[Path]:
    raw = read_json(store, default=[])
    if not isinstance(raw, list):
        return []
    out: list[Path] = []
    for item in raw:
        if isinstance(item, str):
            out.append(Path(item))
    return out


def _save_path_list(store: Path, paths: list[Path]) -> None:
    write_json_atomic(store, [str(p) for p in paths], base=app_data_dir())


def _add_to_path_list(store: Path, path: Path, *, limit: int) -> list[Path]:
    """Resolve *path*, dedupe, prepend, truncate, persist.

    Mirrors :func:`add_recent_file` so the two MRU lists feel the same to
    callers; the only difference is which JSON file the entries land in.
    """
    updated = dedupe_prepend(path, _load_path_list(store), limit)
    _save_path_list(store, updated)
    return updated


def recent_audio_source_folders() -> list[Path]:
    """Most-recently-used folders for the Audio Studio's source pages."""
    return _load_path_list(_audio_source_folders_path())


def add_recent_audio_source_folder(path: Path, limit: int = 10) -> list[Path]:
    return _add_to_path_list(_audio_source_folders_path(), path, limit=limit)


def clear_recent_audio_source_folders() -> None:
    _save_path_list(_audio_source_folders_path(), [])


def recent_audiobook_files() -> list[Path]:
    """Most-recently-used finished audiobooks (master + project files)."""
    return _load_path_list(_audiobook_files_path())


def add_recent_audiobook_file(path: Path, limit: int = 10) -> list[Path]:
    return _add_to_path_list(_audiobook_files_path(), path, limit=limit)


def remove_recent_audiobook_file(path: Path) -> list[Path]:
    """Drop one entry from the audiobook MRU (the file itself is untouched).

    Lets a library list/tree tidy away a finished or moved book without clearing
    the whole list. The standalone Studio's home-page library binds Delete to
    this; it is a general utility, so it lives here for both embedded and
    standalone.
    """
    store = _audiobook_files_path()
    key = path_key(path)
    remaining = [entry for entry in _load_path_list(store) if path_key(entry) != key]
    _save_path_list(store, remaining)
    return remaining


def clear_recent_audiobook_files() -> None:
    _save_path_list(_audiobook_files_path(), [])


def _is_fixed_drive(path: Path) -> bool:
    """True only when *path* can be positively confirmed to live on a fixed,
    internal drive.

    Deliberately conservative: anything we cannot confirm is fixed -- a
    removable/USB drive, a network share, a RAM disk, an unknown type, or any
    non-Windows platform -- returns False. Callers use this to decide whether a
    missing file may be auto-dropped; a False result means "keep it", because a
    file that is 'missing' on a detached USB or network drive usually means the
    drive is gone, not that the file was deleted (#14)."""
    if sys.platform != "win32":
        return False
    anchor = path.anchor  # e.g. "C:\\"; empty for a relative or UNC-less path
    if not anchor:
        return False
    try:
        import ctypes

        drive_type = ctypes.windll.kernel32.GetDriveTypeW(anchor)  # type: ignore[attr-defined]
    except (OSError, AttributeError, ValueError):
        return False
    return int(drive_type) == _DRIVE_FIXED


def safe_to_probe(path: Path | str) -> bool:
    """True when asking the file system about *path* cannot stall on a network.

    On Windows only a confirmed fixed drive qualifies: a UNC share, a mapped or
    removable drive, or anything unknown can block for the SMB timeout when it
    is offline, so callers at launch treat it as "cannot say" instead of
    waiting (#2996, #3091). A UNC path is refused on its spelling alone; a
    drive letter is checked with ``GetDriveTypeW``, which reads the drive
    table. Elsewhere a probe is allowed, as before.
    """
    if sys.platform != "win32":
        return True
    text = str(path)
    if text.startswith(("\\\\", "//")):
        return False  # a UNC share: never asked, not even for its drive type
    return _is_fixed_drive(Path(text))


def prune_missing_recent_files(
    paths: list[Path], *, enabled: bool
) -> tuple[list[Path], list[Path]]:
    """Split *paths* into (kept, removed).

    When *enabled*, an entry is removed only when it both (a) no longer exists
    on disk and (b) sits on a confirmed fixed/internal drive. Entries on
    removable/network/unknown drives are never probed and always kept, so a
    detached USB or offline share doesn't wipe its recent files (#14). When
    *enabled* is False this is a no-op and nothing is removed."""
    if not enabled:
        return list(paths), []
    kept: list[Path] = []
    removed: list[Path] = []
    for path in paths:
        # Check drive type first so removable/network paths are never probed
        # (their existence check can be slow or hang on a detached drive).
        if not _is_fixed_drive(path):
            kept.append(path)
            continue
        try:
            exists = path.exists()
        except OSError:
            exists = True  # keep on any access error rather than risk a wrong drop
        (kept if exists else removed).append(path)
    return kept, removed
