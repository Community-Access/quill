"""Locate ``git`` and ``gh`` executables: system PATH first, QUILL-managed
vendor copy second, following the packaging plan in
``docs/planning/github.md`` section 2.

Design:

- **Prefer the system's own copy.** Most development machines already have
  `git`; using it directly avoids a duplicate install and any version-drift
  reasoning. The bundled copy (fetched on demand via
  ``quill.core.release_assets``, same mechanism as Pandoc/Vosk/Kokoro/the
  braille pack) exists specifically for the user who has never installed
  either -- exactly the person the local-git accessibility work in
  ``quill.core.local_git`` is for.
- **A narrow subprocess allowlist**, mirroring the reasoning behind
  ``quill.core.ai.external_engine``'s ``_ENGINE_EXECUTABLE_BASENAMES`` but
  scoped to this module's own boundary: a tampered settings file (or a
  vendor directory an attacker could write to) must never turn a git-
  integration feature into an arbitrary-executable launcher.
- No network calls here. This module only *locates* binaries; fetching a
  missing one is ``release_assets.fetch_component``'s job, triggered by an
  explicit user action in Help > Download Optional Components.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.paths import app_data_dir

#: Basenames this module will ever treat as a legitimate git/gh executable.
#: Enforced by :func:`validate_executable` before any resolved path is handed
#: to a subprocess call -- the one place every local-git and gh-bridge call
#: site should route through.
_GIT_EXECUTABLE_BASENAMES = frozenset({
    "git",
    "git.exe",
    "gh",
    "gh.exe",
})


class GitBinaryError(CodedError):
    """Raised when a resolved or configured executable fails validation."""

    code = "QUILL-GIT-BINARY-INVALID"


def _vendor_dir() -> Path:
    """Where QUILL's own bundled git/gh land, mirroring the braille pack's
    ``app_data_dir() / "vendor" / <name>`` convention."""
    return app_data_dir() / "vendor" / "git"


def vendor_dir() -> Path:
    """Public accessor for the shared git/gh vendor directory, for the
    ``release_assets.fetch_component`` download target and the Download
    Optional Components removal path (``quill.core.optional_components``)."""
    return _vendor_dir()


def validate_executable(path: Path) -> Path:
    """Raise :class:`GitBinaryError` unless *path*'s basename is an allowed
    git/gh executable name. Callers use this right before building a
    subprocess command line, so a corrupted or tampered path can never
    silently become "run whatever this string points at"."""
    if path.name.lower() not in _GIT_EXECUTABLE_BASENAMES:  # shutil.which says git.EXE
        raise GitBinaryError(f"Refusing to run {path}: not a recognized git/gh executable name.")
    return path


def _vendor_candidate(basename: str) -> Path:
    exe = f"{basename}.exe" if sys.platform == "win32" else basename
    if basename == "git":
        # MinGit's git.exe lives at <vendor_dir>/cmd/git.exe, alongside
        # sibling etc/, mingw64/, usr/ folders it needs at runtime -- see the
        # "git-windows" ASSETS entry in quill.core.release_assets for why the
        # fetched layout is nested rather than flat.
        return _vendor_dir() / "cmd" / exe
    return _vendor_dir() / exe


def _first_usable(basename: str) -> Path | None:
    """The first of ``PATH`` and the vendor copy that is a real git/gh executable.

    ``shutil.which`` on Windows also answers for ``git.cmd`` or ``gh.bat`` (a
    shim some package managers install). That is not a name QUILL runs, and it
    used to raise out of the availability check instead of reading as "not
    available" (#4714 row 18); now it is skipped and the vendor copy is tried.
    """
    on_path = shutil.which(basename)
    if on_path and Path(on_path).name.lower() in _GIT_EXECUTABLE_BASENAMES:
        return Path(on_path)
    candidate = _vendor_candidate(basename)
    if candidate.exists():
        return validate_executable(candidate)
    return None


def resolve_git() -> Path | None:
    """Return a usable ``git`` executable: system ``PATH`` first, then the
    QUILL-managed vendor copy. ``None`` if neither is present."""
    return _first_usable("git")


def resolve_gh() -> Path | None:
    """Return a usable ``gh`` executable: system ``PATH`` first, then the
    QUILL-managed vendor copy. ``None`` if neither is present."""
    return _first_usable("gh")


def _bundled_mingit() -> Path:
    """Where a MinGit bundled with the shared runtime would sit.

    Nothing ships there yet; a later release adds it. ``sys.executable`` is the
    runtime's own ``python(w).exe``, so ``<runtime>/mingit/cmd/git.exe``.
    """
    exe = "git.exe" if sys.platform == "win32" else "git"
    return Path(sys.executable).resolve().parent / "mingit" / "cmd" / exe


def find_git() -> Path | None:
    """The ``git`` that Clone Repository runs, or ``None`` when there is none.

    In order: a ``QUILL_GIT`` override (dev builds only, like every other
    ``QUILL_*`` path override, so a release build never runs a path from the
    environment), then a MinGit bundled with the runtime, then the system's
    ``git`` on ``PATH``, then the copy Download Optional Components fetches.
    Every answer passes :func:`validate_executable`, so whatever is found is a
    file named git or git.exe and nothing else.
    """
    import os

    from quill.core import paths

    override = os.environ.get("QUILL_GIT", "").strip()
    if override and paths._DEV_BUILD:
        candidate = Path(override)
        if candidate.is_file():
            return validate_executable(candidate)
    bundled = _bundled_mingit()
    if bundled.is_file():
        return validate_executable(bundled)
    return resolve_git()


def git_available() -> bool:
    return resolve_git() is not None


def gh_available() -> bool:
    return resolve_gh() is not None


__all__ = [
    "GitBinaryError",
    "find_git",
    "gh_available",
    "git_available",
    "resolve_gh",
    "resolve_git",
    "validate_executable",
    "vendor_dir",
]
