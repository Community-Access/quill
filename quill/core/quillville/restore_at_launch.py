"""Restore Family Settings from inside an app: made ready now, written at the next launch.

QuillVille restores at once because it can refuse while any app it changes is
open, and it is never one of them in a way that matters (it reloads its own
file). An app's own **File > Restore Family Settings** cannot do that: the app
asking is open, and so is the shared ``settings.json`` it reads, which an open
app writes back when it closes. Writing the backup's files underneath it would
be undone the moment the person closed the app they restored from.

So the app checks and asks exactly as QuillVille does -- which apps the backup
changes, that every *other* QUILL app is closed, Yes or No -- and on Yes copies
the backup here (:func:`stage_restore`). Nothing in any app's data folder is
written then. The next QUILL app to start while no other is open writes it
(:func:`apply_pending_restore`, called by
:func:`quill.core.data_location.apply_pending_at_launch`, which every app's
``main()`` already runs before it reads a data file) and says what it restored.

The copy is kept in :func:`quill.core.paths.machine_local_dir`, never in a synced
Data Folder: a restore made ready on one computer must not be applied by the
other one when the sync client brings it across.

The engine is :mod:`quill.core.quillville.backup`, unchanged: the same file,
the same inventory, the same refusal to write anything it does not know.
wx-free and strict-typed; every failure is reported, never raised.
"""

from __future__ import annotations

import json
import logging
import shutil
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.quillville.backup import (
    SECRETS_NOTE,
    BackupSource,
    RestoreResult,
    describe_backup,
    restore_family_settings,
)

__all__ = [
    "PENDING_NAME",
    "PendingRestore",
    "apply_pending_restore",
    "discard_pending_restore",
    "join_names",
    "open_family_apps",
    "pending_restore",
    "ready_message",
    "restored_message",
    "stage_restore",
    "waiting_message",
]

logger = logging.getLogger(__name__)

#: The staged copy of the backup, and the note saying which apps it restores.
PENDING_NAME = "pending-family-restore.zip"
_NOTE_NAME = "pending-family-restore.json"


@dataclass(frozen=True, slots=True)
class PendingRestore:
    """A restore somebody said Yes to, waiting for the next launch."""

    archive: Path
    #: The backup's own file name, for the sentence that reports it.
    source_name: str
    #: ``(key, name)`` of every app it restores.
    apps: tuple[tuple[str, str], ...]


def _folder(folder: Path | None) -> Path:
    if folder is not None:
        return folder
    from quill.core.paths import machine_local_dir

    return machine_local_dir()


def join_names(names: Sequence[str]) -> str:
    """``A``, ``A and B``, ``A, B and C``: how the family lists apps aloud."""
    items = [name for name in names if name]
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def stage_restore(source: Path, *, folder: Path | None = None) -> PendingRestore | None:
    """Copy the backup at *source* to wait for the next launch; None when it is not one.

    Replaces any restore already waiting: the last Yes is the one that counts.
    """
    contents = describe_backup(source)
    if contents is None or not contents.apps:
        return None
    home = _folder(folder)
    archive = home / PENDING_NAME
    try:
        home.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, archive)
        from quill.core.storage import write_json_atomic

        write_json_atomic(
            home / _NOTE_NAME,
            {"source": source.name, "apps": [list(item) for item in contents.apps]},
        )
    except OSError as error:
        logger.warning("Could not make the restore ready: %s", error)
        archive.unlink(missing_ok=True)
        return None
    return PendingRestore(archive, source.name, contents.apps)


def pending_restore(*, folder: Path | None = None) -> PendingRestore | None:
    """The restore waiting for a launch, or None. Costs one ``stat`` when there is none."""
    home = _folder(folder)
    archive = home / PENDING_NAME
    if not archive.is_file():
        return None
    try:
        raw = json.loads((home / _NOTE_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raw = {}
    apps: list[tuple[str, str]] = []
    for item in raw.get("apps") or [] if isinstance(raw, dict) else []:
        if isinstance(item, list) and len(item) == 2:
            apps.append((str(item[0]), str(item[1])))
    if not apps:
        contents = describe_backup(archive)
        apps = list(contents.apps) if contents is not None else []
    source = str(raw.get("source") or archive.name) if isinstance(raw, dict) else archive.name
    return PendingRestore(archive, source, tuple(apps))


def discard_pending_restore(*, folder: Path | None = None) -> None:
    """Forget a waiting restore (applied, or no longer wanted)."""
    home = _folder(folder)
    for name in (PENDING_NAME, _NOTE_NAME):
        try:
            (home / name).unlink(missing_ok=True)
        except OSError as error:
            logger.warning("Could not remove %s: %s", name, error)


def open_family_apps(*, exclude: str = "") -> list[str]:
    """The names of the QUILL apps open on this computer now, except *exclude* (a key).

    Read from each app's single-instance guard, the way QuillVille's list shows
    "running"; an app whose guard cannot be read is not named. Never raises.
    """
    try:
        from quill.core.quillville.builtin import builtin_catalogue
        from quill.core.quillville.local import default_environment, probe_running

        env = default_environment()
        names: list[str] = []
        for app in builtin_catalogue().apps:
            if app.key == exclude or app.name in names:
                continue
            if probe_running(app, env) is True:
                names.append(app.name)
        return names
    except Exception:  # noqa: BLE001 - "cannot tell" must never stop a restore or a launch
        logger.debug("Could not read which family apps are open", exc_info=True)
        return []


def apply_pending_restore(
    *,
    folder: Path | None = None,
    sources: Sequence[BackupSource] | None = None,
    others_open: Callable[[], list[str]] | None = None,
    tell: Callable[[str], None] | None = None,
) -> RestoreResult | None:
    """Write a waiting restore, if there is one and no other QUILL app is open.

    Returns None when nothing was waiting or it must wait longer (another app is
    open: the copy stays for the next launch). Otherwise the result, and the
    copy is gone whether it worked or not, so a damaged backup is reported
    once rather than at every start. *tell* (a launch's native message box) is
    given the sentence for either outcome.
    """
    waiting = pending_restore(folder=folder)
    if waiting is None:
        return None
    if others_open is None:
        from quill.core.self_update import running_app_key

        key = ""
        try:
            key = running_app_key()
        except Exception:  # noqa: BLE001 - an unknown app is simply not excluded
            key = ""
        open_now = open_family_apps(exclude=key)
    else:
        open_now = others_open()
    if open_now:
        logger.info("Pending family restore deferred: %s open", ", ".join(open_now))
        if tell is not None:
            tell(waiting_message(open_now))
        return None
    keys = {key for key, _name in waiting.apps} or None
    result = restore_family_settings(waiting.archive, sources=sources, only_apps=keys)
    discard_pending_restore(folder=folder)
    if tell is not None:
        tell(restored_message(result, waiting.source_name))
    return result


def ready_message(app_name: str, names: Sequence[str]) -> str:
    """Said once the restore is made ready, after Yes."""
    return (
        f"The restore is ready. Close {app_name} now: the settings of "
        f"{join_names(names)} are put back the next time a QUILL app starts while "
        "no other QUILL app is open."
    )


def waiting_message(open_now: Sequence[str]) -> str:
    """Why a waiting restore was not applied at this launch."""
    return (
        "Your settings restore is still waiting, because "
        f"{join_names(open_now)} {'is' if len(open_now) == 1 else 'are'} open. "
        "It happens the next time a QUILL app starts while no other QUILL app is open."
    )


def restored_message(result: RestoreResult, source_name: str) -> str:
    """What a launch says after it applied a waiting restore."""
    if not result.restored:
        return (
            f"The settings in {source_name} could not be restored. "
            "Nothing was changed. " + " ".join(result.failed[:3])
        ).strip()
    message = f"Restored from {source_name}: {join_names(result.apps)}."
    if result.failed:
        count = len(result.failed)
        message += f" {count} {'file' if count == 1 else 'files'} could not be restored."
    return f"{message} {SECRETS_NOTE}"
