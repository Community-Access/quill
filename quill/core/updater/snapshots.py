"""The copy of an app's settings saved when it joins Beta or Dev (plan 5.4).

"Before switching, Quill Radio saves a copy of your favorites, history and
settings" is a promise the risk dialog makes, so it is kept *before* the
channel changes: if the copy cannot be made, the switch does not happen.

Each app reuses the backup it already has rather than inventing a format:

=========== ===================================================================
QUILL       a zip of the small settings files in QUILL's data folder
QUILL Lite  a zip of the catalogue-owned settings files in Lite's own folder
Quill Radio ``radio.backup.create_backup`` (a ``.qrbackup``), no recordings
QUILL Cast  ``podcasts.backup.create_backup`` (a ``.qcbackup``), no episodes
Other apps  a zip of the exact files named in the release catalogue
=========== ===================================================================

Stored at ``<data folder>/channel-snapshots/<app>-<version>-<reason>-<stamp>``,
with ``<copy>.ledger.json`` beside it: the data-format versions the copy holds,
so restoring it can set the ledger back to match. The newest ``joined-*`` copy
is always kept (it is the way back from Beta); of the rest, the three newest.

:func:`restore_snapshot` puts a copy back (plan 5.4): it first saves a
``before-restore`` copy of how things are now -- so nothing is thrown away --
then writes the copy's files back, leaves alone any shared file a sibling on
Beta or Dev wrote a newer version of, and lowers the ledger to what the copy
holds. Radio and Cast restore through their own backup code; QUILL and QUILL
Lite copies are zips of their settings files.

wx-free and strict-typed.
"""

from __future__ import annotations

import re
import zipfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from quill.core.error_codes import CodedError
from quill.core.release_catalog import PRODUCTS, data_dir, product
from quill.core.storage import write_bytes_atomic

__all__ = [
    "KEEP_PER_APP",
    "RestoreOutcome",
    "SnapshotError",
    "data_folder",
    "restore_snapshot",
    "snapshot_dir",
    "take_snapshot",
]

KEEP_PER_APP = 3
#: A settings copy is tens of kilobytes; anything this large is not settings.
_MAX_FILE_BYTES = 5 * 1024 * 1024
_EXTENSIONS = {
    item.key: ".qrbackup" if item.key == "radio" else ".qcbackup" if item.key == "cast" else ".zip"
    for item in PRODUCTS
    if item.has_updater_profile
}


class SnapshotError(CodedError):
    """The copy could not be made; :attr:`reason` says why, in plain words."""

    code = "QUILL-UPDATE-CHANNEL-SNAPSHOT-FAILED"

    @property
    def reason(self) -> str:
        return str(self.args[0]) if self.args else ""


def data_folder(app_key: str) -> Path:
    """The folder *app_key* keeps its settings in."""
    return data_dir(app_key)


def snapshot_dir(app_key: str, *, data: Path | None = None) -> Path:
    return (data or data_folder(app_key)) / "channel-snapshots"


def _zip_product(app_key: str, source: Path, dest: Path) -> Path:
    files = [
        source / name
        for name in product(app_key).snapshot_files
        if (source / name).is_file() and (source / name).stat().st_size <= _MAX_FILE_BYTES
    ]
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path, arcname=path.name)
    return dest


def _radio(source: Path, dest: Path, version: str) -> Path:
    from quill.core.radio.backup import SNAPSHOT_DATA_FILES, create_backup

    return create_backup(
        source, dest, include_recordings=False, app_version=version, files=SNAPSHOT_DATA_FILES
    )


def _cast(source: Path, dest: Path, version: str) -> Path:
    from quill.core.podcasts.backup import create_backup

    return create_backup(source, dest, include_episodes=False, app_version=version)


_Adapter = Callable[[Path, Path, str], Path]

_ADAPTERS: dict[str, _Adapter] = {
    "radio": _radio,
    "cast": _cast,
}


def _product_adapter(app_key: str) -> _Adapter:
    def write(source: Path, dest: Path, _version: str) -> Path:
        return _zip_product(app_key, source, dest)

    return write


for _product in PRODUCTS:
    if _product.has_updater_profile and _product.key not in _ADAPTERS:
        _ADAPTERS[_product.key] = _product_adapter(_product.key)


def _safe(text: str) -> str:
    return re.sub(r"[^0-9A-Za-z.\-]+", "-", text).strip("-") or "unknown"


def take_snapshot(
    app_key: str,
    version: str,
    reason: str,
    *,
    data: Path | None = None,
    now: datetime | None = None,
) -> Path:
    """Save the copy and return its path; raise :class:`SnapshotError` if not.

    *reason* is ``joined-beta``, ``joined-dev`` or ``before-update``.
    """
    adapter = _ADAPTERS.get(app_key)
    if adapter is None:
        raise SnapshotError(f"there is no way to copy settings for {app_key} yet")
    source = data or data_folder(app_key)
    from quill.core.data_format_ledger import read_ledger
    from quill.core.data_formats import formats_for

    ledger = read_ledger(source)
    if ledger.read_failed:
        raise SnapshotError("The saved data format history could not be read. Try again.")
    held = {f.id: ledger.high(f.id) for f in formats_for(app_key) if ledger.high(f.id)}
    folder = snapshot_dir(app_key, data=source)
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%d-%H%M%S")
    dest = folder / f"{app_key}-{_safe(version)}-{_safe(reason)}-{stamp}{_EXTENSIONS[app_key]}"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        # Retries within one second must never truncate or unlink the
        # previous recovery point, even when this attempt fails.
        for index in range(100):
            candidate = dest if not index else dest.with_stem(f"{dest.stem}-{index:02d}")
            if candidate.with_name(candidate.name + _SIDECAR).exists():
                continue
            try:
                candidate.touch(exist_ok=False)
            except FileExistsError:
                continue
            dest = candidate
            break
        else:
            raise OSError("could not reserve a new recovery copy")
    except OSError as error:
        raise SnapshotError(str(error)) from error
    try:
        written = adapter(source, dest, version)
        if read_ledger(source) != ledger:
            raise SnapshotError("The data format history changed during the copy. Try again.")
        _write_ledger_sidecar(written, held)
    except Exception as error:  # noqa: BLE001 - any failure means "no copy", said plainly
        try:
            dest.unlink(missing_ok=True)
        except OSError:
            pass
        raise SnapshotError(str(error) or error.__class__.__name__) from error
    _prune(folder, app_key)
    return written


_SIDECAR = ".ledger.json"


def _write_ledger_sidecar(copy: Path, held: dict[str, int]) -> None:
    """Remember which data-format versions this copy holds (for the restore)."""
    from quill.core.storage import write_json_atomic

    write_json_atomic(copy.with_name(copy.name + _SIDECAR), {"version": 1, "formats": held})


def _read_ledger_sidecar(copy: Path) -> dict[str, int] | None:
    """Only absent metadata belongs to the legacy fallback path."""
    from quill.core.storage import StoreUnreadableError, read_json_strict

    missing = object()
    try:
        raw = read_json_strict(copy.with_name(copy.name + _SIDECAR), missing)
    except (StoreUnreadableError, RecursionError) as error:
        raise SnapshotError("The copy's data format history could not be read.") from error
    if raw is missing:
        return None
    if isinstance(raw, dict) and raw.get("version") == 1:
        formats = raw.get("formats")
        if isinstance(formats, dict) and all(
            type(version) is int and version >= 0 for version in formats.values()
        ):
            return formats
    raise SnapshotError("The copy's data format history is incomplete or unsupported.")


def _prune(folder: Path, app_key: str) -> None:
    mine = sorted(
        (
            path
            for path in folder.glob(f"{app_key}-*")
            if path.is_file() and not path.name.endswith(_SIDECAR)
        ),
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )
    joined = next((path for path in mine if "-joined-" in path.name), None)
    others = [path for path in mine if path != joined]
    for old in others[KEEP_PER_APP:]:
        for doomed in (old, old.with_name(old.name + _SIDECAR)):
            try:
                doomed.unlink(missing_ok=True)
            except OSError:
                pass


# -- putting a copy back (plan 5.4) --------------------------------------------


@dataclass(frozen=True)
class RestoreOutcome:
    #: The copy of how things were just before the restore.
    before: Path
    restored: tuple[str, ...]
    #: Shared files left as they were (a sibling on Beta or Dev wrote them).
    kept: tuple[str, ...]


def _restore_zip(copy: Path, target: Path, only: set[str] | None = None) -> list[str]:
    """Write a settings zip back. *only* limits it to those names -- QUILL's data
    folder is shared with Quill Radio and QUILL Cast, so QUILL puts back its own
    settings and keys and never another app's files."""
    restored = []
    with zipfile.ZipFile(copy) as archive:
        for info in archive.infolist():
            name = info.filename
            if info.is_dir() or "/" in name or "\\" in name or not name.endswith(".json"):
                continue
            if ":" in name or (only is not None and name not in only):
                continue
            write_bytes_atomic(target / name, archive.read(info))
            restored.append(name)
    return restored


def restore_snapshot(
    app_key: str,
    copy: Path,
    *,
    version_now: str,
    keep_shared: tuple[str, ...] = (),
    fallback_formats: dict[str, int] | None = None,
    data: Path | None = None,
    now: datetime | None = None,
) -> RestoreOutcome:
    """Put *copy* back into *app_key*'s data folder. Raises :class:`SnapshotError`.

    *keep_shared* are shared format ids a sibling on Beta or Dev wrote; their
    files stay as they are. *fallback_formats* is what to lower the ledger to
    when the copy predates its ledger sidecar (the Stable build's formats).
    """
    from quill.core.data_format_ledger import lower
    from quill.core.data_formats import FORMATS, formats_for

    target = data or data_folder(app_key)
    if not copy.is_file():
        raise SnapshotError("the saved copy is no longer there")
    held = _read_ledger_sidecar(copy)
    before = take_snapshot(app_key, version_now, "before-restore", data=target, now=now)
    # Never write and then repair a sibling's files. It could save another
    # bookmark between those two writes, or the restore could stop midway.
    protected = {name for fmt in FORMATS if fmt.id in keep_shared for name in fmt.files}
    kept_files = {name for name in protected if (target / name).is_file()}
    try:
        if app_key == "radio":
            from quill.core.radio.backup import SNAPSHOT_DATA_FILES
            from quill.core.radio.backup import restore_backup as radio_restore

            # Earlier full backups may include Cast data that Radio shares.
            allowed = frozenset(SNAPSHOT_DATA_FILES) - protected
            restored = list(radio_restore(copy, target, only_data=allowed).data_files)
        elif app_key == "cast":
            from quill.core.podcasts.backup import CAST_DATA_FILES
            from quill.core.podcasts.backup import restore_backup as cast_restore

            allowed = frozenset(CAST_DATA_FILES) - protected
            restored = list(cast_restore(copy, target, only_data=allowed).data_files)
        else:
            own = {name for fmt in formats_for(app_key) for name in fmt.files}
            restored = _restore_zip(copy, target, own - protected)
        if held is None:
            held = dict(fallback_formats or {})
        # A sidecar describes the whole profile. Lower only formats that
        # actually came back, never a sibling's or an absent file's version.
        mine = {
            f.id
            for f in formats_for(app_key)
            if f.files and set(f.files).issubset(restored) and f.id not in keep_shared
        }
        versions = {k: v for k, v in held.items() if k in mine}
        if versions:
            lower(target, versions, f"{app_key} restored copy")
    except Exception as error:  # noqa: BLE001 - preserve the recovery path
        raise SnapshotError(
            f"Some files may have changed. Your pre-restore copy is {before}. "
            f"{str(error) or error.__class__.__name__}"
        ) from error
    return RestoreOutcome(before, tuple(restored), tuple(sorted(kept_files)))
