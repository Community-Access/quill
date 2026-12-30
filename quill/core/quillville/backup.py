"""Back Up and Restore Family Settings: one zip for everything a person set up.

``quillville-hub.md`` section 10. **Back Up Family Settings** writes one ordinary
ZIP holding what every app in the family keeps that a person made -- settings,
keys, abbreviations, dictionaries, sound schemes, favorites, subscriptions,
places, profiles -- each under ``apps/<app key>/``, plus a manifest saying what
is inside, which accounts to sign in to again, and what was left out because it
is large. **Restore Family Settings** reads it back after the caller has said
which apps it will touch (:func:`describe_backup`) and that every one of them is
closed.

Three rules:

* **A declared inventory, not "everything in the folder."** What travels is
  the ``backup`` rows of :mod:`quill.core.quillville.backup_inventory`, a table
  in which every file and folder an app keeps has a row -- carried, or left out
  with a written reason (a cache, a log, something about this computer, a
  secret, a download). A gate fails when an app starts keeping something the
  table has no row for, which is what keeps this complete as the code grows.
* **No secrets, ever.** Passwords, keys and tokens live in the Windows
  credential store and in DPAPI-protected files, which cannot be read on
  another computer anyway. No file whose name says it holds one is carried,
  and any value inside a settings file that is a DPAPI blob or is named like a
  secret is taken out before it is written. The *names* of the accounts those
  secrets belonged to do travel, so the restore can say which ones to sign in
  to again (:mod:`quill.core.quillville.backup_extras`).
* **Restore writes only what it knows.** An entry that is not in this build's
  inventory, has an unsafe path, is not valid JSON or text, or is a kind of
  file its row does not carry is skipped, never written: a backup is not a way
  to drop a file into a data folder.

**Older backups.** A format-1 backup (the 2026-12-27 engine) holds one level of
``apps/<key>/<file>.json``; every one of those files still has a ``backup``
row, and a file is matched by the folder its app key lives in, not by which
app's row names it now, so a file that changed hands between apps still comes
back. ``tests/unit/core/quillville/fixtures/family-backup-2026-12-27.zip`` is
such a backup, restored by the tests. A format-3 backup (issue #5290) says which
folder a file came from when its app keeps files in more than one; one that
does not need to is still written as format 2. The layout, and how an older
backup that cannot say is read, are in :mod:`quill.core.quillville.backup_layout`.

wx-free and strict-typed; every failure is reported, never raised.
"""

from __future__ import annotations

import json
import os
import zipfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.quillville.backup_layout import (
    KEY_RE,
    NOT_A_BACKUP_SENTENCE,
    TOO_NEW_SENTENCE,
    RestoreTargets,
    archive_relative,
    entry_kind,
    home_location,
    layout_problem,
    name_ok,
    plan_restore,
)
from quill.core.quillville.backup_scrub import (
    SECRETS_NOTE,
    is_secret_name,
    scrub_secrets,
    sign_in_sentence,
)

__all__ = [
    "EXTENSION",
    "FORMAT_VERSION",
    "MANIFEST_NAME",
    "SECRETS_NOTE",
    "SUMMARY_NAME",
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
    "sign_in_sentence",
]

EXTENSION = ".zip"
MANIFEST_NAME = "quillville-backup.json"
#: A plain-text copy of the summary, for a person who opens the zip years later.
SUMMARY_NAME = "What is in this backup.txt"
#: The newest format this build reads. It writes format 2 unless a file needs
#: its folder named (:mod:`quill.core.quillville.backup_layout`).
FORMAT_VERSION = 3
_PLAIN_FORMAT = 2
_MAX_UNCOMPRESSED = 256 * 1024 * 1024
#: A folder bigger than this is named in the summary instead of carried.
_MAX_FOLDER = 64 * 1024 * 1024
_MAX_FILE = 16 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class BackupSource:
    """One app's files in one folder: where they live and which they are.

    *files* are names relative to *folder*: a file (``macros.json``), a file in
    a folder (``dictionaries/personal.json``), a whole folder
    (``sound_schemes/``) or a pattern (``preset-*.json``).
    """

    app_key: str
    app_name: str
    folder: Path
    files: tuple[str, ...]
    location: str = ""


def default_sources() -> list[BackupSource]:
    """Every app's carried files on this computer, from the backup inventory."""
    from quill.core.quillville.backup_extras import app_name, location_dir
    from quill.core.quillville.backup_inventory import backed_up

    grouped: dict[tuple[str, str], list[str]] = {}
    for entry in backed_up():
        grouped.setdefault((entry.app, entry.location), []).append(entry.name)
    folders: dict[str, Path | None] = {}
    sources: list[BackupSource] = []
    for (key, location), files in grouped.items():
        if location not in folders:
            folders[location] = location_dir(location)
        folder = folders[location]
        if folder is None:
            continue
        sources.append(BackupSource(key, app_name(key), folder, tuple(files), location))
    return sources


def _deduplicated(sources: Sequence[BackupSource]) -> list[BackupSource]:
    """Each (folder, name) owned once, by the first app that names it."""
    seen: set[tuple[str, str]] = set()
    out: list[BackupSource] = []
    for source in sources:
        files: list[str] = []
        for name in source.files:
            marker = (str(source.folder).lower(), name.lower())
            if marker in seen or not name_ok(name):
                continue
            seen.add(marker)
            files.append(name)
        out.append(
            BackupSource(
                source.app_key, source.app_name, source.folder, tuple(files), source.location
            )
        )
    return out


def _expand(source: BackupSource, oversize: list[tuple[BackupSource, str]]) -> Iterator[str]:
    """The files on disk that *source*'s names cover, relative and ``/``-separated."""
    for spec in source.files:
        if spec.endswith("/"):
            root = source.folder / spec.rstrip("/")
            if not root.is_dir():
                continue
            found: list[str] = []
            total = 0
            for folder, _dirs, names in os.walk(root):
                for name in sorted(names):
                    path = Path(folder) / name
                    relative = path.relative_to(source.folder).as_posix()
                    if not name_ok(relative) or entry_kind(relative, in_folder=True) is None:
                        continue
                    try:
                        total += path.stat().st_size
                    except OSError:
                        continue
                    found.append(relative)
            if total > _MAX_FOLDER:
                oversize.append((source, spec))
                continue
            yield from sorted(found)
        elif "*" in spec:
            if source.folder.is_dir():
                for path in sorted(source.folder.glob(spec)):
                    if path.is_file() and name_ok(path.name):
                        yield path.name
        elif (source.folder / spec).is_file():
            yield spec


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
    #: The accounts to sign in to again on the new computer, by name.
    sign_in_again: tuple[str, ...] = ()
    #: "App: what, in <folder> (size)" for each large thing left out.
    left_out: tuple[str, ...] = ()


def _read_entry(path: Path, kind: str) -> tuple[bytes, Any, int]:
    """The bytes to store, the parsed JSON (or None), and how many secrets came out."""
    if path.stat().st_size > _MAX_FILE and kind != "bytes":
        raise ValueError("too large for a settings file")
    if kind == "json":
        data = json.loads(path.read_text(encoding="utf-8"))
        clean, removed = scrub_secrets(data)
        return json.dumps(clean, indent=2, ensure_ascii=False).encode("utf-8"), clean, removed
    if kind == "text":
        return path.read_text(encoding="utf-8").encode("utf-8"), None, 0
    return path.read_bytes(), None, 0


def backup_family_settings(
    target: Path, *, stamped: str, sources: Sequence[BackupSource] | None = None
) -> BackupResult:
    """Write *target*: every app's carried files that exist, a manifest, no secrets.

    *stamped* is the ISO-8601 time the caller supplies (clock-free here).
    """
    from quill.core.quillville.backup_extras import (
        accounts_in,
        left_out,
        location_dir,
        secret_markers_present,
    )
    from quill.core.quillville.backup_inventory import ENTRIES

    defaults = sources is None
    chosen = _deduplicated(sources if sources is not None else default_sources())
    apps: list[dict[str, Any]] = []
    names: list[str] = []
    scrubbed: list[str] = []
    failed: list[str] = []
    parsed: dict[str, Any] = {}
    oversize: list[tuple[BackupSource, str]] = []
    count = 0
    layout = RestoreTargets.build(chosen)
    located = False
    entries: set[str] = set()
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for source in chosen:
                written: list[str] = []
                for relative in _expand(source, oversize):
                    kind = entry_kind(relative, in_folder="/" in relative)
                    if kind is None:
                        continue
                    stored = archive_relative(source, relative)
                    entry = f"apps/{source.app_key}/{stored}"
                    if entry.casefold() in entries:
                        # Never two entries of one name: the restore could not
                        # tell them apart (issue #5290).
                        failed.append(f"{source.app_name}, {relative}: named twice")
                        continue
                    try:
                        payload, data, removed = _read_entry(source.folder / relative, kind)
                    except (OSError, ValueError) as exc:
                        failed.append(f"{source.app_name}, {relative}: {exc}")
                        continue
                    if removed:
                        scrubbed.append(f"{source.app_key}/{relative}: {removed} values")
                    if data is not None and source.location:
                        parsed[f"{source.location}/{relative}"] = data
                    archive.writestr(entry, payload)
                    entries.add(entry.casefold())
                    located = located or stored != relative
                    located = located or layout.carried_elsewhere(source, relative)
                    written.append(stored)
                if written:
                    existing = next((a for a in apps if a["key"] == source.app_key), None)
                    if existing is not None:
                        existing["files"].extend(written)
                    else:
                        apps.append({
                            "key": source.app_key,
                            "name": source.app_name,
                            "files": written,
                        })
                        names.append(source.app_name)
                    count += len(written)
            accounts = accounts_in(parsed)
            if defaults:
                folders = {s.location: s.folder for s in chosen if s.location}

                def exists(path: str) -> bool:
                    location, _, rest = path.partition("/")
                    base = folders.get(location)
                    return base is not None and (base / rest.rstrip("/")).exists()

                accounts += [n for n in secret_markers_present(exists) if n not in accounts]
                large = [item.sentence() for item in left_out(ENTRIES, folders=location_dir)]
            else:
                large = []
            large += [
                f"{source.app_name}: {spec.rstrip('/')}, in {source.folder / spec.rstrip('/')} "
                "(too large for a settings backup)"
                for source, spec in oversize
            ]
            summary = _summary(names, accounts, large)
            archive.writestr(
                MANIFEST_NAME,
                json.dumps(
                    {
                        "format": FORMAT_VERSION if located else _PLAIN_FORMAT,
                        "kind": "quillville-family-settings",
                        "created": stamped,
                        "apps": apps,
                        "secrets_removed": scrubbed,
                        "sign_in_again": accounts,
                        "left_out": large,
                        "note": SECRETS_NOTE,
                    },
                    indent=2,
                    ensure_ascii=False,
                ),
            )
            archive.writestr(SUMMARY_NAME, summary.replace("\n", "\r\n"))
    except OSError as exc:
        return BackupResult(False, f"The backup could not be written: {exc}")
    return BackupResult(
        True,
        _message(names, accounts, large),
        tuple(names),
        count,
        tuple(scrubbed),
        tuple(failed),
        tuple(accounts),
        tuple(large),
    )


def _count_apps(count: int) -> str:
    return "1 app" if count == 1 else f"{count} apps"


def _message(names: Sequence[str], accounts: Sequence[str], large: Sequence[str]) -> str:
    if not names:
        head = "There were no settings to back up yet."
    else:
        head = f"Backed up the settings of {_count_apps(len(names))}: {', '.join(names)}."
    parts = [head]
    if large:
        parts.append(
            "Left out: copy large folders by hand where appropriate, "
            "or follow the app-specific backup instructions: " + "; ".join(large) + "."
        )
    parts.append(sign_in_sentence(accounts))
    return " ".join(parts)


def _summary(names: Sequence[str], accounts: Sequence[str], large: Sequence[str]) -> str:
    lines = ["QUILL family settings backup", ""]
    lines.append("Settings of: " + (", ".join(names) if names else "nothing yet"))
    lines.append("")
    lines.append("Sign in again on the new computer to:")
    lines += [f"  {name}" for name in accounts] or ["  nothing: no saved sign-ins were found"]
    lines.append("")
    lines.append(
        "Left out (copy large folders by hand, or follow the app-specific backup instructions):"
    )
    lines += [f"  {item}" for item in large] or ["  nothing"]
    lines.append("")
    lines.append(SECRETS_NOTE)
    return "\n".join(lines) + "\n"


@dataclass(frozen=True, slots=True)
class BackupContents:
    """What a backup holds, for the confirmation before Restore."""

    created: str
    #: ``(key, name)`` of every app whose settings it carries.
    apps: tuple[tuple[str, str], ...]
    files: tuple[str, ...]
    note: str
    #: The accounts to sign in to again after restoring, by name.
    sign_in_again: tuple[str, ...] = ()
    left_out: tuple[str, ...] = ()
    format: int = 1


def describe_backup(source: Path) -> BackupContents | None:
    """The manifest of a family backup, or None when *source* is not one."""
    try:
        with zipfile.ZipFile(source) as archive:
            raw = json.loads(archive.read(MANIFEST_NAME).decode("utf-8"))
            listed = archive.namelist()
            names = set(listed)
            accounts = _manifest_accounts(raw, archive, names)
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
        if not KEY_RE.fullmatch(key):
            continue
        present = [str(name) for name in entry.get("files") or [] if f"apps/{key}/{name}" in names]
        if present:
            apps.append((key, str(entry.get("name") or key)))
            files.extend(f"{key}/{name}" for name in present)
    large = raw.get("left_out")
    try:
        form = int(raw.get("format") or 1)
    except (TypeError, ValueError):
        form = 1
    if layout_problem(listed, form) is not None:
        # One name twice, or a folder mark where none belongs: which file is
        # which cannot be told, so this is not a backup to offer (issue #5290).
        return None
    return BackupContents(
        str(raw.get("created") or ""),
        tuple(apps),
        tuple(files),
        str(raw.get("note") or ""),
        tuple(accounts),
        tuple(str(item) for item in large) if isinstance(large, list) else (),
        form,
    )


def _manifest_accounts(raw: Any, archive: zipfile.ZipFile, names: set[str]) -> list[str]:
    """The manifest's list; for a format-1 backup, read from the account files it holds."""
    if isinstance(raw, dict) and isinstance(raw.get("sign_in_again"), list):
        return [str(item) for item in raw["sign_in_again"] if str(item).strip()][:100]
    from quill.core.quillville.backup_extras import ACCOUNT_LISTS, accounts_in

    wanted = {spec.path.split("/", 1)[1] for spec in ACCOUNT_LISTS}
    parsed: dict[str, Any] = {}
    for entry in names:
        parts = entry.split("/", 2)
        if len(parts) == 3 and parts[0] == "apps" and parts[2] in wanted:
            location = home_location(parts[1])
            try:
                parsed[f"{location}/{parts[2]}"] = json.loads(archive.read(entry).decode("utf-8"))
            except (KeyError, ValueError, UnicodeDecodeError):
                continue
    return accounts_in(parsed)


def _declared_format(archive: zipfile.ZipFile) -> int:
    """The format a manifest claims, for explaining a refusal; 1 when it says none."""
    try:
        raw = json.loads(archive.read(MANIFEST_NAME).decode("utf-8"))
        return int(raw.get("format") or 1) if isinstance(raw, dict) else 1
    except (KeyError, ValueError, TypeError, UnicodeDecodeError):
        return 1


@dataclass(frozen=True, slots=True)
class RestoreResult:
    ok: bool
    message: str
    #: The apps whose settings were written back, by name.
    apps: tuple[str, ...] = ()
    restored: int = 0
    skipped: tuple[str, ...] = ()
    failed: tuple[str, ...] = ()
    #: The accounts to sign in to again, from the backup's manifest.
    sign_in_again: tuple[str, ...] = ()


def restore_family_settings(
    source: Path,
    *,
    sources: Sequence[BackupSource] | None = None,
    only_apps: set[str] | None = None,
) -> RestoreResult:
    """Write the backup's files back into each app's data folder, overwriting.

    Only files this build's inventory carries are written: JSON validated and
    through the atomic write, text as UTF-8, and sounds only inside a carried
    folder. *only_apps* limits it to those app keys (the caller's checklist).
    The caller has confirmed which apps it touches and that they are closed.
    Every entry's folder is decided before the first write, and a backup that
    names one file twice, or two files for one place, writes nothing at all.
    """
    from quill.core.safe_archive import DecompressionBombError, check_zip_safety
    from quill.core.storage import (
        PathEscapeError,
        write_bytes_atomic,
        write_json_atomic,
        write_text_atomic,
    )

    chosen = _deduplicated(sources if sources is not None else default_sources())
    targets = RestoreTargets.build(chosen)
    contents = describe_backup(source)
    accounts = contents.sign_in_again if contents is not None else ()
    restored = 0
    apps: list[str] = []
    skipped: list[str] = []
    failed: list[str] = []
    try:
        with zipfile.ZipFile(source) as archive:
            check_zip_safety(archive, max_total=_MAX_UNCOMPRESSED)
            names = archive.namelist()
            if MANIFEST_NAME not in names:
                return RestoreResult(False, NOT_A_BACKUP_SENTENCE)
            if contents is None:
                # A name twice reads as its own sentence; anything else is not a backup.
                problem = layout_problem(names, _declared_format(archive))
                return RestoreResult(False, problem or NOT_A_BACKUP_SENTENCE)
            if not 1 <= contents.format <= FORMAT_VERSION:
                return RestoreResult(False, TOO_NEW_SENTENCE)
            plan = plan_restore(
                names,
                contents.format,
                targets,
                only_apps,
                (skipped, failed),
                reserved=(MANIFEST_NAME, SUMMARY_NAME),
            )
            if isinstance(plan, str):
                return RestoreResult(False, plan, sign_in_again=tuple(accounts))
            for item in plan:
                relative, folder, kind, label = item.relative, item.folder, item.kind, item.label
                try:
                    raw = archive.read(item.entry)
                    if kind == "json":
                        data = json.loads(raw.decode("utf-8"))
                    elif kind == "text":
                        text = raw.decode("utf-8")
                except (KeyError, ValueError, UnicodeDecodeError):
                    failed.append(f"{label}, {relative}: damaged in the backup")
                    continue
                target = folder / Path(*relative.split("/"))
                try:
                    if kind == "json":
                        if target.name == "podcasts_library.json":
                            from quill.core.podcasts.public_collection_release import (
                                require_shared_payload,
                            )

                            require_shared_payload(data)
                        write_json_atomic(target, data, base=folder, sort_keys=False)
                    elif kind == "text":
                        write_text_atomic(target, text, base=folder)
                    else:
                        write_bytes_atomic(target, raw, base=folder)
                except (OSError, ValueError, PathEscapeError) as exc:
                    failed.append(f"{label}, {relative}: {exc}")
                    continue
                restored += 1
                if label not in apps:
                    apps.append(label)
    except (OSError, zipfile.BadZipFile, DecompressionBombError):
        return RestoreResult(False, NOT_A_BACKUP_SENTENCE)
    if not restored:
        message = "Nothing was restored."
    else:
        message = f"Restored the settings of {_count_apps(len(apps))}: {', '.join(apps)}."
    if failed:
        message += f" {len(failed)} could not be restored."
    if restored:
        message += " " + sign_in_sentence(accounts)
    return RestoreResult(
        restored > 0 or not failed,
        message,
        tuple(apps),
        restored,
        tuple(skipped),
        tuple(failed),
        tuple(accounts),
    )
