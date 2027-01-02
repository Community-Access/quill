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

import logging
import os
import tempfile
import uuid
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from quill.core.file_lock import serialized_write
from quill.core.quillville.backup import (
    BackupSource,
    RestoreResult,
    restore_family_settings,
    sign_in_sentence,
)
from quill.core.quillville.restore_stage_archive import (
    RestoreReview,
    copy_approved_archive,
    move_family_restore_archive,
    publish_family_restore_archive,
    review_restore_source,
    stage_comment,
    staged_source_name,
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
    "review_restore_source",
    "restored_message",
    "stage_restore",
    "waiting_message",
]

logger = logging.getLogger(__name__)

#: The staged copy of the backup, and the optional legacy note.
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
    fingerprint: str


def _folder(folder: Path | None) -> Path:
    if folder is not None:
        return folder
    from quill.core.paths import family_machine_local_dir

    return family_machine_local_dir()


def join_names(names: Sequence[str]) -> str:
    """``A``, ``A and B``, ``A, B and C``: how the family lists apps aloud."""
    items = [name for name in names if name]
    if len(items) <= 1:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def stage_restore(
    source: Path,
    *,
    folder: Path | None = None,
    approved: RestoreReview | None = None,
) -> PendingRestore | None:
    """Replace a prior approved restore only after a complete, validated copy."""
    expected = approved if approved is not None else review_restore_source(source)
    if expected is None:
        return None
    home = _folder(folder)
    archive = home / PENDING_NAME
    note = home / _NOTE_NAME
    temp: Path | None = None
    try:
        home.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".family-restore-", suffix=".tmp", dir=home)
        os.close(fd)
        temp = Path(name)
        copy_approved_archive(source, temp)
        actual = review_restore_source(temp)
        if actual != expected:
            return None
        stage_comment(temp, source.name, expected)
        prepared = review_restore_source(temp)
        if prepared is None or prepared.contents != expected.contents:
            return None
        # Older readers derive apps from the actual ZIP without the optional
        # note. Refuse an invalid legacy pair rather than grant fresh authority.
        with serialized_write(archive):
            if archive.is_file() and note.exists() and pending_restore(folder=home) is None:
                return None
            note.unlink(missing_ok=True)
            publish_family_restore_archive(temp, archive)
        return PendingRestore(archive, source.name, expected.contents.apps, prepared.fingerprint)
    except (OSError, ValueError, zipfile.BadZipFile) as error:
        logger.warning("Could not make the restore ready: %s", error)
        return None
    finally:
        if temp is not None:
            try:
                temp.unlink(missing_ok=True)
            except OSError as error:
                logger.warning("Could not remove incomplete restore copy: %s", error)


def pending_restore(*, folder: Path | None = None) -> PendingRestore | None:
    """The exact approved restore waiting for a launch, never an unchecked note."""
    home = _folder(folder)
    archive = home / PENDING_NAME
    if not archive.is_file():
        return None
    reviewed = review_restore_source(archive)
    if reviewed is None:
        return None
    source_name = staged_source_name(archive, reviewed, home / _NOTE_NAME)
    if source_name is None:
        return None
    return PendingRestore(archive, source_name, reviewed.contents.apps, reviewed.fingerprint)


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
    """Claim and apply one approved archive; a partial restore is never auto-retried."""
    home = _folder(folder)
    active = home / PENDING_NAME
    if not active.is_file() and not any(home.glob("pending-family-restore-interrupted-*.zip")):
        return None
    try:
        with serialized_write(active):
            if not active.is_file():
                _report_interrupted(home, tell)
                return None
            return _apply_claim(home, sources, others_open, tell)
    except OSError as error:
        logger.warning("Could not acquire the family restore lock: %s", error)
        if tell is not None:
            tell("The family settings restore is busy. Its backup remains stored.")
        return None


def _report_interrupted(home: Path, tell: Callable[[str], None] | None) -> None:
    if tell is None:
        return
    for held in home.glob("pending-family-restore-interrupted-*.zip"):
        recovered = held.with_name(held.name.replace("-interrupted-", "-held-", 1))
        try:
            move_family_restore_archive(held, recovered)
        except OSError:
            recovered = held
        tell(
            "A previous family restore was interrupted before its result was recorded. "
            f"Some settings may have changed. Its backup is kept at {recovered}. "
            "Nothing will retry automatically. Review your settings and explicitly choose "
            "Restore Family Settings again if needed."
        )


def _apply_claim(
    home: Path,
    sources: Sequence[BackupSource] | None,
    others_open: Callable[[], list[str]] | None,
    tell: Callable[[str], None] | None,
) -> RestoreResult | None:
    active = home / PENDING_NAME
    waiting = pending_restore(folder=home)
    if others_open is None:
        from quill.core.self_update import running_app_key

        key = ""
        try:
            key = running_app_key()
        except Exception:  # noqa: BLE001 - an unknown app is simply not excluded
            key = ""

        def probe() -> list[str]:
            return open_family_apps(exclude=key)

    else:
        probe = others_open
    open_now = probe()
    if open_now:
        logger.info("Pending family restore deferred: %s open", ", ".join(open_now))
        if tell is not None:
            tell(waiting_message(open_now))
        return None
    # Claim before writing any settings. A second launch cannot consume the
    # same active archive, and an interrupted/partial attempt is never
    # automatically repeated over settings a person may edit afterward.
    held = home / f"pending-family-restore-interrupted-{uuid.uuid4().hex}.zip"
    try:
        move_family_restore_archive(active, held)
    except OSError as error:
        logger.warning("Could not claim the waiting restore: %s", error)
        return None
    applying = False
    uncertain = False
    try:
        note = home / _NOTE_NAME
        reviewed = review_restore_source(held)
        if (
            waiting is None
            or reviewed is None
            or reviewed.fingerprint != waiting.fingerprint
            or reviewed.contents.apps != waiting.apps
        ):
            result = RestoreResult(False, "The waiting restore is damaged or changed.")
        elif probe():
            result = RestoreResult(False, "Another family app opened before restoration.")
        else:
            note.unlink(missing_ok=True)
            keys = {key for key, _name in waiting.apps}
            applying = True
            result = restore_family_settings(held, sources=sources, only_apps=keys)
    except (OSError, ValueError) as error:
        logger.warning("Could not apply the waiting restore: %s", error)
        uncertain = applying
        result = RestoreResult(False, "The waiting restore could not be completed.")
    complete = result.ok and result.restored > 0 and not result.failed and not result.skipped
    cleanup_failed = False
    if complete:
        try:
            held.unlink()
        except OSError as error:
            logger.warning("Could not remove completed restore copy: %s", error)
            cleanup_failed = True
    if not complete or cleanup_failed:
        recovered = held.with_name(held.name.replace("-interrupted-", "-held-", 1))
        try:
            move_family_restore_archive(held, recovered)
            held = recovered
        except OSError as error:
            logger.warning("Could not mark the interrupted restore copy: %s", error)
    if tell is not None:
        name = waiting.source_name if waiting is not None else PENDING_NAME
        message = (
            "The restore stopped before its final result. Some settings may have changed."
            if uncertain
            else restored_message(result, name)
        )
        if cleanup_failed:
            message += f" The completed backup could not be removed and remains at {held}."
        if not complete:
            message += (
                f" The backup was kept at {held}. It will not retry automatically. "
                "Review the result and choose Restore Family Settings again if you want to retry."
            )
        tell(message)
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
            "Nothing was changed. " + " ".join([result.message, *result.failed[:3]])
        ).strip()
    message = f"Restored from {source_name}: {join_names(result.apps)}."
    if result.failed or result.skipped:
        count = len(result.failed) + len(result.skipped)
        message += f" {count} {'file' if count == 1 else 'files'} could not be restored."
    return f"{message} {sign_in_sentence(result.sign_in_again)}"
