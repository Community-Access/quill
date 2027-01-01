from __future__ import annotations

import os
import sys
import time
from functools import lru_cache
from pathlib import Path

from quill.core.storage import read_json, write_json_atomic

_VALID_MODES = {"appdata", "portable", "custom"}


#: Every launcher basename a portable QuillVille bundle can have at its root.
#:
#: This list *is* portable mode. A bundle is only recognised as portable when
#: one of these sits beside a ``data/`` folder, so an app whose name is missing
#: here does not merely lose a feature -- it silently writes the user's
#: settings, recovery files and history into ``%APPDATA%`` on the host machine,
#: which is the one thing somebody running from a USB stick is relying on it not
#: to do. It fails quietly and it fails on somebody else's computer.
#:
#: Five names were missing until 2026-09-09 -- QUILL Lite, Inkwell, Beacon,
#: Social and Cast's registry spelling -- so five products' portable builds did
#: exactly that. The list was hand-maintained in two places and the tests named
#: four products explicitly, so adding a sixth app was always going to repeat
#: it. ``tests/unit/core/test_storage_mode.py`` now cross-checks this against
#: ``scripts/build_native_launcher.py::PRODUCTS``, which is the authority for
#: what each build actually writes, so a new app fails the build instead.
#:
#: Both spellings of Cast are kept: Windows filenames are case-insensitive, so
#: the older ``QUILLCast.exe`` never broke, but an exact match should not depend
#: on that.
PORTABLE_LAUNCHER_EXES: tuple[str, ...] = (
    "quill.exe",
    "QuillRadio.exe",
    "QuillWeather.exe",
    "QuillAudioStudio.exe",
    "QuillCast.exe",
    "QUILLCast.exe",
    "QuillConverter.exe",
    "QuillLite.exe",
    "QuillInkwell.exe",
    "QuillTranscribe.exe",
    "QuillVille.exe",
    "QuillBeacon.exe",
    "QuillSocial.exe",
    "QuillPlayer.exe",
    "QuillMediaPlayer.exe",
    "QuillPress.exe",
    "QuillGitHub.exe",
    "QuillScan.exe",
)


#: Answers already worked out, by folder: (the folder's own timestamp, when the
#: answer was worked out, answer). Starting an app asks this over a hundred
#: times, and each answer costs about nine disk lookups.
_evidence_seen: dict[str, tuple[int, float, bool]] = {}

#: How long an answer is kept. Adding or removing anything in an NTFS folder
#: changes its timestamp, so a change is noticed at once; a FAT or exFAT stick
#: may not record it, and there the answer is out of date for this long at most.
#: A folder that changed this recently is always looked at again, because two
#: changes close together can carry the same timestamp.
_EVIDENCE_SECONDS = 2.0


def _has_portable_evidence(anchor: Path) -> bool:
    """Return True when *anchor* looks like a portable QUILL bundle."""
    try:
        stamp = anchor.stat().st_mtime_ns
    except OSError:
        return False
    key = str(anchor)
    seen = _evidence_seen.get(key)
    now = time.monotonic()
    settled = abs(time.time() - stamp / 1e9) > _EVIDENCE_SECONDS
    if seen is not None and settled and seen[0] == stamp and now - seen[1] < _EVIDENCE_SECONDS:
        return seen[2]
    answer = _look_for_portable_evidence(anchor)
    _evidence_seen[key] = (stamp, now, answer)
    return answer


def _look_for_portable_evidence(anchor: Path) -> bool:
    """Return True when *anchor* looks like a portable QUILL bundle.

    The portable bundle layout is now ``quill.exe`` at the anchor root
    plus a sibling ``data/`` folder the build script creates for the
    user. The ``data/`` folder is the L-9-equivalent evidence: it is a
    deliberate filesystem action by the user (or by the build, which
    only stages files in the bundle directory it controls), not an
    attacker-injectable env-var value.

    ``run-quill.cmd`` is also accepted as back-compat evidence so a
    beta-1 portable bundle (which had the .cmd but no ``data/`` folder)
    keeps working until the user upgrades to a bundle that ships the
    ``data/`` folder.
    """
    if not anchor.is_dir():
        return False
    # Capture uses a persistent marker so clearing its data does not switch editions.
    if (anchor / "QuillCapture.exe").is_file() and (anchor / "capture-portable.flag").is_file():
        return (anchor / "data").is_dir()
    has_exe = any((anchor / name).is_file() for name in PORTABLE_LAUNCHER_EXES)
    has_data = (anchor / "data").is_dir()
    if has_exe and has_data:
        return True
    has_cmd = (anchor / "run-quill.cmd").is_file()
    return has_cmd


@lru_cache(maxsize=8)
def _executable_folders(executable: str) -> tuple[Path, ...]:
    """The folders around the running program, which cannot move while it runs."""
    exe = Path(executable).resolve()
    # Walk up to three levels: bundle root, bundle/python/ (where the
    # embedded runtime lives), and one more in case the launcher was
    # started via a wrapper that lives a level deeper than the bundle.
    parents: list[Path] = [exe.parent, exe.parent.parent]
    if exe.parent.parent != exe.parent:
        parents.append(exe.parent.parent.parent)
    return tuple(parents)


def _resolve_app_root() -> Path | None:
    """Return the verified portable-install root, or None.

    Mirrors ``paths.py::new_install_marker_path()``'s anchor-resolution
    chain (duplicated rather than imported to avoid a circular import,
    since ``paths.py`` imports this module): ``QUILL_APP_ROOT`` (set
    unconditionally by the launcher at startup) is accepted as a hint,
    then we walk up from ``sys.executable`` for a Start-Menu-style
    launch straight into ``python\\pythonw.exe`` or the hoisted
    ``quill.exe`` at the bundle root.

    L-9: a bare env var value is never trusted on its own. A candidate
    is only accepted when ``_has_portable_evidence`` returns True --
    either ``quill.exe`` + ``data/`` (the new layout) or the legacy
    ``run-quill.cmd`` marker.
    """
    env_root = os.environ.get("QUILL_APP_ROOT")
    if env_root:
        candidate = Path(env_root).expanduser().resolve()
        if _has_portable_evidence(candidate):
            return candidate
    for candidate in _executable_folders(sys.executable):
        if _has_portable_evidence(candidate):
            return candidate
    return None


def portable_root_dir() -> Path | None:
    """Return the candidate portable-mode data folder, or None.

    The ``data`` subfolder need not exist yet -- it is created on demand
    the first time the user opts into portable mode (the Setup Wizard's
    data-location page, or Preferences). Returning a path here only means
    "this is a verified portable bundle"; whether it is actually *used*
    still depends on the saved storage mode (see :func:`load_storage_mode`).
    """
    anchor = _resolve_app_root()
    if anchor is None:
        return None
    return (anchor / "data").resolve()


def storage_mode_path() -> Path | None:
    paths = storage_mode_paths()
    if not paths:
        return None
    return paths[0]


def storage_mode_paths() -> tuple[Path, ...]:
    """Where ``storage-mode.json`` itself is read from / written to.

    Outside a portable bundle it is the appdata file, so non-portable users
    can still save an explicit "appdata" or "custom" choice (#615).

    Inside a verified bundle it is the bundle's own file and *only* that one.
    Until 2026-09-25 the host's ``%APPDATA%\\Quill\\storage-mode.json`` was
    read as well -- first, whenever the bundle's marker was missing or not
    writable -- so a stick carried to any computer where somebody had once
    saved an explicit data location put everything it wrote onto that
    computer's hard drive: a write-protected stick, a read-only attribute, or a
    deleted marker was enough. A portable copy's answer lives in the bundle; a
    missing or unreadable marker there means "never chosen", which in a bundle
    means portable (see ``paths.app_data_dir``). Saving on a read-only bundle
    now fails with the ``PermissionError`` every caller already reports,
    instead of quietly writing a choice to the host that would then be ignored.
    """
    root = portable_root_dir()
    if root is None:
        return (_fallback_storage_mode_path(),)
    return (root / "storage-mode.json",)


def _fallback_storage_mode_path() -> Path:
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata).expanduser().resolve() / "Quill" / "storage-mode.json"
    return Path.home() / ".quill" / "storage-mode.json"


def _read_storage_mode_document() -> dict | None:
    for path in storage_mode_paths():
        if not path.exists():
            continue
        raw = read_json(path, default={})
        if not isinstance(raw, dict):
            continue
        mode = raw.get("mode")
        if isinstance(mode, str) and mode in _VALID_MODES:
            return raw
    return None


def load_storage_mode() -> str | None:
    document = _read_storage_mode_document()
    if document is None:
        return None
    mode = document.get("mode")
    return mode if isinstance(mode, str) else None


def custom_path() -> Path | None:
    """Return the saved custom data directory when ``mode == "custom"``."""
    document = _read_storage_mode_document()
    if document is None or document.get("mode") != "custom":
        return None
    raw_path = document.get("path")
    if not isinstance(raw_path, str) or not raw_path.strip():
        return None
    return Path(raw_path).expanduser().resolve()


def save_storage_mode(mode: str, *, path: Path | None = None) -> None:
    if mode not in _VALID_MODES:
        raise ValueError(f"Unknown storage mode: {mode}")
    if mode == "custom" and path is None:
        raise ValueError("Custom storage mode requires a path")
    document: dict[str, object] = {"mode": mode}
    if mode == "custom" and path is not None:
        document["path"] = str(path)
    paths = storage_mode_paths()
    if not paths:
        raise RuntimeError("Portable root is not configured")
    last_error: PermissionError | None = None
    for candidate in paths:
        try:
            write_json_atomic(candidate, document)
            return
        except PermissionError as error:
            last_error = error
    assert last_error is not None
    raise last_error
