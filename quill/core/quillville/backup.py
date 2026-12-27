"""Back Up and Restore Family Settings: one zip for every app's settings.

``quillville-hub.md`` section 10. **Back Up Family Settings** writes one ordinary
ZIP holding the settings files of every app in the family, each under
``apps/<app key>/``, plus a manifest saying what is inside. **Restore Family
Settings** reads it back after the caller has said which apps it will touch
(:func:`describe_backup`) and that every one of them is closed.

The same three rules as :mod:`quill.core.setup_transfer`, which does this for
Quill Radio and QUILL Cast and whose inventory is reused here:

* **A declared inventory, not "everything in the folder."** Each app's files
  are the ones the release catalogue already names as its settings
  (``ReleaseProduct.snapshot_files``), Radio's and Cast's are
  :data:`quill.core.setup_transfer.ITEMS`, and QuillVille's is its own file.
  Caches, logs, recordings and libraries of media are never in it.
* **No secrets, ever.** Passwords, keys and tokens live in the Windows
  credential store and in DPAPI-protected files, which cannot be read on
  another computer anyway. No file whose name says it holds one is carried,
  and any value inside a settings file that is a DPAPI blob is taken out
  before it is written; the manifest and the result both say so
  (:data:`SECRETS_NOTE`).
* **Restore writes only what it knows.** An entry that is not in this
  build's inventory, has a path in its name, or is not valid JSON is skipped,
  never written: a backup is not a way to drop a file into a data folder.

wx-free and strict-typed; every failure is reported, never raised.
"""

from __future__ import annotations

import json
import re
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

__all__ = [
    "EXTENSION",
    "MANIFEST_NAME",
    "PLAYER_FILES",
    "SCAN_FILES",
    "SECRETS_NOTE",
    "BackupContents",
    "BackupResult",
    "BackupSource",
    "RestoreResult",
    "backup_family_settings",
    "default_sources",
    "describe_backup",
    "is_secret_name",
    "restore_family_settings",
    "scrub_secrets",
]

EXTENSION = ".zip"
MANIFEST_NAME = "quillville-backup.json"
FORMAT_VERSION = 1
_MAX_UNCOMPRESSED = 256 * 1024 * 1024

SECRETS_NOTE = (
    "Passwords, keys and sign-ins are not included. Windows protects them for "
    "this computer only, so they have to be entered again on another one."
)

#: A file whose name says any of these never goes in a backup.
_SECRET_NAME_PARTS = ("secret", "credential", "token", "password", "keys.enc", "passkey")
_EXCLUDED_SUFFIXES = (".enc", ".dpapi", ".log", ".lock", ".tmp")
_EXCLUDED_NAME_PARTS = ("cache", "history-log")
#: Settings keys whose value is a secret however it is spelled.
_SECRET_KEY_RE = re.compile(r"(^|_)(password|secret|token|api_key|apikey)$", re.IGNORECASE)
#: The base64 and hex spellings of the header every DPAPI blob starts with.
_DPAPI_PREFIXES = ("AQAAANCMnd8BFdERjHoAwE", "01000000d08c9ddf")
_KEY_RE = re.compile(r"^[a-z0-9]+$")
_FILE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.json$")

#: The Player's own settings beside the shared ones (its options are in settings.json).
PLAYER_FILES = (
    "player_sound.json",
    "playback_speed.json",
    "listening_positions.json",
    "player-plugins.json",
)
#: QUILL Scan's settings, in its own folder (``quill.io.scanning.scan_paths``).
SCAN_FILES = (
    "options.json",
    "ocr.json",
    "describe.json",
    "folders.json",
    "page_labels.json",
    "tray.json",
)


@dataclass(frozen=True, slots=True)
class BackupSource:
    """One app's settings: where they live and which files they are."""

    app_key: str
    app_name: str
    folder: Path
    files: tuple[str, ...]


def is_secret_name(filename: str) -> bool:
    """Whether *filename* is one a backup never carries (secrets, caches, logs)."""
    low = filename.lower()
    return (
        any(part in low for part in _SECRET_NAME_PARTS)
        or low.endswith(_EXCLUDED_SUFFIXES)
        or any(part in low for part in _EXCLUDED_NAME_PARTS)
    )


def _looks_like_dpapi(value: str) -> bool:
    text = value.strip()
    if text.lower().startswith("dpapi:"):
        return True
    return any(
        text.startswith(prefix) or text.lower().startswith(prefix) for prefix in _DPAPI_PREFIXES
    )


def scrub_secrets(data: Any) -> tuple[Any, int]:
    """*data* with every DPAPI blob and secret-named value taken out, and how many."""
    removed = 0

    def walk(node: Any) -> Any:
        nonlocal removed
        if isinstance(node, dict):
            kept: dict[str, Any] = {}
            for key, value in node.items():
                if (
                    isinstance(value, str)
                    and value
                    and (_looks_like_dpapi(value) or _SECRET_KEY_RE.search(str(key)))
                ):
                    removed += 1
                    continue
                kept[str(key)] = walk(value)
            return kept
        if isinstance(node, list):
            out = []
            for item in node:
                if isinstance(item, str) and _looks_like_dpapi(item):
                    removed += 1
                    continue
                out.append(walk(item))
            return out
        return node

    return walk(data), removed


def default_sources() -> list[BackupSource]:
    """Every app's settings on this computer, from the family's own inventories."""
    from quill.core import release_catalog
    from quill.core.paths import app_data_dir
    from quill.core.setup_transfer import ITEMS

    sources: list[BackupSource] = []
    for product in release_catalog.PRODUCTS:
        if not product.snapshot_files:
            continue
        try:
            folder = release_catalog.data_dir(product.key)
        except Exception:  # noqa: BLE001 - an app whose data folder cannot be found is skipped
            continue
        sources.append(BackupSource(product.key, product.name, folder, product.snapshot_files))
    shared = app_data_dir()
    radio = tuple(item.filename for item in ITEMS if item.app in ("radio", "both"))
    cast = tuple(item.filename for item in ITEMS if item.app == "cast")
    sources.append(BackupSource("radio", "Quill Radio", shared, radio))
    sources.append(BackupSource("cast", "QUILL Cast", shared, cast))
    # Neither the Player nor QUILL Scan names a settings file in the release
    # catalogue (it lists update snapshots), so their inventories are here.
    # Left out on purpose: the Player's media_paths.json (folders on this
    # computer), and Scan's scanner.json (this computer's scanner), keys.json
    # and phone.json (a pairing with this computer).
    sources.append(BackupSource("player", "QUILL Player", shared, PLAYER_FILES))
    try:
        from quill.io.scanning.scan_paths import config_dir

        sources.append(BackupSource("quillscan", "QUILL Scan", config_dir(), SCAN_FILES))
    except Exception:  # noqa: BLE001 - a Scan folder that cannot be found is skipped
        pass
    from quill.core.quillville.settings import SETTINGS_FILE

    sources.append(BackupSource("quillville", "QuillVille", shared, (SETTINGS_FILE,)))
    return sources


def _deduplicated(sources: Sequence[BackupSource]) -> list[BackupSource]:
    """Each (folder, file) owned once, by the first app that names it."""
    seen: set[tuple[str, str]] = set()
    out: list[BackupSource] = []
    for source in sources:
        files: list[str] = []
        for name in source.files:
            marker = (str(source.folder).lower(), name.lower())
            if marker in seen or not _FILE_RE.fullmatch(name) or is_secret_name(name):
                continue
            seen.add(marker)
            files.append(name)
        out.append(BackupSource(source.app_key, source.app_name, source.folder, tuple(files)))
    return out


@dataclass(frozen=True, slots=True)
class BackupResult:
    ok: bool
    message: str
    #: The apps whose settings went in, by name.
    apps: tuple[str, ...] = ()
    files: int = 0
    #: "app/file: n values" for every file a secret was taken out of.
    secrets_removed: tuple[str, ...] = ()
    failed: tuple[str, ...] = ()


def backup_family_settings(
    target: Path, *, stamped: str, sources: Sequence[BackupSource] | None = None
) -> BackupResult:
    """Write *target*: every app's settings that exist, a manifest, no secrets.

    *stamped* is the ISO-8601 time the caller supplies (clock-free here).
    """
    chosen = _deduplicated(sources if sources is not None else default_sources())
    apps: list[dict[str, Any]] = []
    names: list[str] = []
    scrubbed: list[str] = []
    failed: list[str] = []
    count = 0
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for source in chosen:
                written: list[str] = []
                for name in source.files:
                    path = source.folder / name
                    if not path.is_file():
                        continue
                    try:
                        data = json.loads(path.read_text(encoding="utf-8"))
                    except (OSError, ValueError) as exc:
                        failed.append(f"{source.app_name}, {name}: {exc}")
                        continue
                    clean, removed = scrub_secrets(data)
                    if removed:
                        scrubbed.append(f"{source.app_key}/{name}: {removed} values")
                    archive.writestr(
                        f"apps/{source.app_key}/{name}",
                        json.dumps(clean, indent=2, ensure_ascii=False),
                    )
                    written.append(name)
                if written:
                    apps.append({"key": source.app_key, "name": source.app_name, "files": written})
                    names.append(source.app_name)
                    count += len(written)
            archive.writestr(
                MANIFEST_NAME,
                json.dumps(
                    {
                        "format": FORMAT_VERSION,
                        "kind": "quillville-family-settings",
                        "created": stamped,
                        "apps": apps,
                        "secrets_removed": scrubbed,
                        "note": SECRETS_NOTE,
                    },
                    indent=2,
                ),
            )
    except OSError as exc:
        return BackupResult(False, f"The backup could not be written: {exc}")
    if not names:
        message = "There were no settings to back up yet. " + SECRETS_NOTE
    else:
        message = (
            f"Backed up the settings of {_count_apps(len(names))}: {', '.join(names)}. "
            + SECRETS_NOTE
        )
    return BackupResult(True, message, tuple(names), count, tuple(scrubbed), tuple(failed))


def _count_apps(count: int) -> str:
    return "1 app" if count == 1 else f"{count} apps"


@dataclass(frozen=True, slots=True)
class BackupContents:
    """What a backup holds, for the confirmation before Restore."""

    created: str
    #: ``(key, name)`` of every app whose settings it carries.
    apps: tuple[tuple[str, str], ...]
    files: tuple[str, ...]
    note: str


def describe_backup(source: Path) -> BackupContents | None:
    """The manifest of a family backup, or None when *source* is not one."""
    try:
        with zipfile.ZipFile(source) as archive:
            raw = json.loads(archive.read(MANIFEST_NAME).decode("utf-8"))
            names = set(archive.namelist())
    except (OSError, KeyError, ValueError, zipfile.BadZipFile, UnicodeDecodeError):
        return None
    if not isinstance(raw, dict) or raw.get("kind") != "quillville-family-settings":
        return None
    apps: list[tuple[str, str]] = []
    files: list[str] = []
    for entry in raw.get("apps") or []:
        if not isinstance(entry, dict):
            continue
        key = str(entry.get("key") or "")
        if not _KEY_RE.fullmatch(key):
            continue
        present = [str(name) for name in entry.get("files") or [] if f"apps/{key}/{name}" in names]
        if present:
            apps.append((key, str(entry.get("name") or key)))
            files.extend(f"{key}/{name}" for name in present)
    return BackupContents(
        str(raw.get("created") or ""), tuple(apps), tuple(files), str(raw.get("note") or "")
    )


@dataclass(frozen=True, slots=True)
class RestoreResult:
    ok: bool
    message: str
    #: The apps whose settings were written back, by name.
    apps: tuple[str, ...] = ()
    restored: int = 0
    skipped: tuple[str, ...] = ()
    failed: tuple[str, ...] = ()


def restore_family_settings(
    source: Path,
    *,
    sources: Sequence[BackupSource] | None = None,
    only_apps: set[str] | None = None,
) -> RestoreResult:
    """Write the backup's settings back into each app's data folder, overwriting.

    Only files in this build's inventory for that app are written, each as
    validated JSON through the atomic write. *only_apps* limits it to those
    app keys (the caller's checklist). The caller has confirmed which apps it
    touches and that they are closed.
    """
    from quill.core.safe_archive import DecompressionBombError, check_zip_safety
    from quill.core.storage import write_json_atomic

    chosen = {
        item.app_key: item
        for item in _deduplicated(sources if sources is not None else default_sources())
    }
    restored = 0
    apps: list[str] = []
    skipped: list[str] = []
    failed: list[str] = []
    try:
        with zipfile.ZipFile(source) as archive:
            check_zip_safety(archive, max_total=_MAX_UNCOMPRESSED)
            if MANIFEST_NAME not in archive.namelist():
                return RestoreResult(False, "That file is not a QuillVille family backup.")
            for entry in archive.namelist():
                if entry == MANIFEST_NAME or entry.endswith("/"):
                    continue
                parts = entry.split("/")
                if len(parts) != 3 or parts[0] != "apps":
                    skipped.append(entry)
                    continue
                key, name = parts[1], parts[2]
                target_source = chosen.get(key)
                if (
                    target_source is None
                    or name not in target_source.files
                    or not _FILE_RE.fullmatch(name)
                ):
                    skipped.append(entry)
                    continue
                if only_apps is not None and key not in only_apps:
                    skipped.append(entry)
                    continue
                try:
                    data = json.loads(archive.read(entry).decode("utf-8"))
                except (KeyError, ValueError, UnicodeDecodeError):
                    failed.append(f"{target_source.app_name}, {name}: damaged in the backup")
                    continue
                try:
                    write_json_atomic(target_source.folder / name, data)
                except OSError as exc:
                    failed.append(f"{target_source.app_name}, {name}: {exc}")
                    continue
                restored += 1
                if target_source.app_name not in apps:
                    apps.append(target_source.app_name)
    except (OSError, zipfile.BadZipFile, DecompressionBombError):
        return RestoreResult(False, "That file is not a QuillVille family backup.")
    if not restored:
        message = "Nothing was restored."
    else:
        message = f"Restored the settings of {_count_apps(len(apps))}: {', '.join(apps)}."
    if failed:
        message += f" {len(failed)} could not be restored."
    return RestoreResult(
        restored > 0 or not failed, message, tuple(apps), restored, tuple(skipped), tuple(failed)
    )
