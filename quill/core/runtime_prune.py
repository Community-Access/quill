"""Remove files an older shared runtime left behind when a newer one is installed over it.

Inno Setup lays a runtime down by copying its payload over whatever is in the
slot folder; it never deletes. That was harmless while every build shipped the
same files, and stopped being harmless on 2026-12-28, when the runtime stopped
shipping a loose ``.py`` copy of every module it already carries in its PYZ
archive (6,547 of its 8,546 ``_internal`` files). Copied over a runtime from
before that, the new payload would leave all 6,547 where they were -- the
listener's file count would not move, and nothing would ever clean them up.

So each runtime build writes a manifest beside its version marker,
``quillville-runtime-files.txt``: every file under ``_internal`` it ships. After
the installer copies a runtime it runs::

    QuillVilleRuntime.exe -m quill.core.runtime_cli prune-stale "<slot folder>"

and this module deletes every file under ``<slot>\\_internal`` the manifest
does not name. Deleting against the **new** manifest, not an old one, is the
point: no installed runtime in the field has a manifest, and none is needed --
whatever is under ``_internal`` and not in the payload just installed is, by
definition, left over from an older build.

What it never touches, whatever the manifest says:

* anything outside ``_internal``: ``tools\\`` (ffmpeg, mpv, deno, Node and the
  language servers, staged per app and unioned across apps), the root files
  (the OptiLab adapter, the marker, the bundled speech model) -- and every
  user file, none of which lives in a runtime slot (settings, recordings and
  the Data folder are under ``%APPDATA%`` or wherever the listener put them);
* what the runtime writes into itself while running: ``__pycache__``,
  ``comtypes\\gen`` and ``win32com\\gen_py`` (generated COM wrappers);
* a folder without the runtime's executable, marker and a well-formed
  manifest of plausible size -- so a bad path cannot become a mass delete.

A file that cannot be deleted (another app is running from this runtime and
has it open) is counted and skipped; the next install tries again. It never
fails the install.

**An app frozen into its own folder** (QUILL Cast's portable, a PyInstaller
onedir) has the same problem with no installer to run anything: the new zip is
unzipped over the old folder. Its build writes ``quill-app-files.txt`` beside
the exe, and :func:`prune_frozen_app_later` -- called by the app's launcher --
runs the same prune on a background thread, once per manifest, silently.
"""

from __future__ import annotations

import hashlib
import os
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

MANIFEST_NAME = "quillville-runtime-files.txt"
_HEADER = "# quillville-runtime-files 1"
#: A real runtime ships thousands of files; a manifest far smaller than that is
#: damaged, and pruning against it would delete the runtime.
_MIN_ENTRIES = 500
_EXE = "QuillVilleRuntime.exe"
_MARKER = "quillville-runtime.json"
#: The same manifest, for an app frozen into its own folder.
APP_MANIFEST_NAME = "quill-app-files.txt"
#: Beside it once pruned: the manifest's digest, so the next unzip prunes again.
APP_PRUNED_NAME = "quill-app-files.pruned"

#: Written by the running runtime into its own folder: never "stale".
_RUNTIME_WRITTEN = (("comtypes", "gen"), ("win32com", "gen_py"))


@dataclass(frozen=True, slots=True)
class PruneResult:
    removed: int
    failed: int
    refused: str = ""  # why nothing was touched, when nothing was


def _files_under(internal: Path) -> list[str]:
    found: list[str] = []
    for current, _dirs, files in os.walk(internal):
        rel_dir = os.path.relpath(current, internal)
        for name in files:
            rel = name if rel_dir == "." else os.path.join(rel_dir, name)
            found.append(rel.replace(os.sep, "/"))
    return sorted(found)


def write_manifest(runtime_dir: Path, name: str = MANIFEST_NAME) -> int:
    """Record every file under ``_internal`` (build time). Returns the count."""
    entries = _files_under(runtime_dir / "_internal")
    text = "\n".join([_HEADER, *entries]) + "\n"
    (runtime_dir / name).write_text(text, encoding="utf-8", newline="\n")
    return len(entries)


def read_manifest(runtime_dir: Path, name: str = MANIFEST_NAME) -> set[str] | None:
    """The manifest's entries, casefolded; None when absent or not well formed."""
    try:
        lines = (runtime_dir / name).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    if not lines or lines[0].strip() != _HEADER:
        return None
    entries = {line.strip().casefold() for line in lines[1:] if line.strip()}
    if len(entries) < _MIN_ENTRIES:
        return None
    if any(entry.startswith("/") or ".." in entry.split("/") for entry in entries):
        return None
    return entries


def _runtime_written(parts: tuple[str, ...]) -> bool:
    lowered = tuple(part.casefold() for part in parts)
    if "__pycache__" in lowered:
        return True
    for prefix in _RUNTIME_WRITTEN:
        size = len(prefix)
        for index in range(len(lowered) - size + 1):
            if lowered[index : index + size] == prefix:
                return True
    return False


def stale_files(
    runtime_dir: Path,
    *,
    exe: str = _EXE,
    marker: str | None = _MARKER,
    manifest_name: str = MANIFEST_NAME,
) -> list[str] | None:
    """Files under ``_internal`` the manifest does not name; None if it refuses."""
    if not (runtime_dir / exe).is_file():
        return None
    if marker is not None and not (runtime_dir / marker).is_file():
        return None
    manifest = read_manifest(runtime_dir, manifest_name)
    if manifest is None:
        return None
    internal = runtime_dir / "_internal"
    if not internal.is_dir():
        return None
    return [
        rel
        for rel in _files_under(internal)
        if rel.casefold() not in manifest and not _runtime_written(tuple(rel.split("/")))
    ]


def prune_stale(
    runtime_dir: Path,
    *,
    exe: str = _EXE,
    marker: str | None = _MARKER,
    manifest_name: str = MANIFEST_NAME,
) -> PruneResult:
    """Delete the stale files and the folders they leave empty. Never raises."""
    try:
        runtime_dir = runtime_dir.resolve()
        stale = stale_files(runtime_dir, exe=exe, marker=marker, manifest_name=manifest_name)
    except OSError as exc:
        return PruneResult(0, 0, refused=f"unreadable: {exc}")
    if stale is None:
        return PruneResult(0, 0, refused="not a runtime folder with a valid file manifest")
    internal = runtime_dir / "_internal"
    removed = failed = 0
    emptied: set[Path] = set()
    for rel in stale:
        try:
            (internal / rel).unlink()
            removed += 1
            emptied.add((internal / rel).parent)
        except OSError:
            failed += 1
    # Only folders this pass emptied, deepest first: an empty folder the new
    # payload ships on purpose is not ours to remove.
    for folder in sorted(emptied, key=lambda p: len(p.parts), reverse=True):
        while folder != internal and internal in folder.parents:
            try:
                folder.rmdir()  # only succeeds when empty
            except OSError:
                break
            folder = folder.parent
    return PruneResult(removed, failed)


def _manifest_digest(folder: Path) -> str:
    return hashlib.sha256((folder / APP_MANIFEST_NAME).read_bytes()).hexdigest()


def prune_app_folder(folder: Path, exe: str) -> PruneResult:
    """Prune a frozen app's own folder against its manifest, once per manifest."""
    try:
        digest = _manifest_digest(folder)
        done = folder / APP_PRUNED_NAME
        if done.is_file() and done.read_text(encoding="utf-8").strip() == digest:
            return PruneResult(0, 0, refused="already pruned for this build")
    except OSError as exc:
        return PruneResult(0, 0, refused=f"no file manifest: {exc}")
    result = prune_stale(folder, exe=exe, marker=None, manifest_name=APP_MANIFEST_NAME)
    if not result.refused and not result.failed:
        try:
            done.write_text(digest, encoding="utf-8")
        except OSError:
            pass  # read-only folder: try again next start, harmlessly
    return result


def prune_frozen_app_later() -> bool:
    """From a frozen app's launcher: prune its own folder in the background.

    Silent either way -- the leftovers are inert (the frozen importer never
    reads them), so a failure costs disk space, not behaviour. False when this
    is not a frozen app with a manifest beside it (a source run, the shared
    runtime, whose installer prunes it).
    """
    if not getattr(sys, "frozen", False):
        return False
    exe = Path(sys.executable)
    folder = exe.parent
    if not (folder / APP_MANIFEST_NAME).is_file():
        return False
    threading.Thread(
        target=prune_app_folder, args=(folder, exe.name), name="quill-app-prune", daemon=True
    ).start()
    return True
