"""The per-machine ledger of the newest data format ever written (plan 5.1).

``data-format-ledger.json`` sits in each data folder -- the shared
``%APPDATA%\\Quill`` (QUILL, Quill Radio, QUILL Cast), QUILL Lite's own folder,
or a portable copy's ``data`` folder -- and remembers, for each
:mod:`quill.core.data_formats` id, the highest version any build has written
there, and which build it was::

    {"version": 1,
     "formats": {"radio.favorites": {"high": 1, "by": "radio 3.2.0",
                                     "at": "2026-10-03T09:00:00+00:00"}}}

Each app calls :func:`record_running_build` once at start-up, before its first
save. The numbers only ever go up -- except through :func:`lower`, which only
a restore of a saved copy calls, because the files are then genuinely older.
"Is it safe to go back to Stable?" is answered from here
(:func:`quill.core.updater.going_back.downgrade_verdict`).

Recording never raises and never blocks a launch. wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from quill.core.data_formats import DataFormat, formats_for
from quill.core.file_lock import guarded_write
from quill.core.storage import StoreUnreadableError, read_json_strict, write_json_atomic

__all__ = [
    "LEDGER_NAME",
    "Ledger",
    "LedgerEntry",
    "ledger_folder",
    "lower",
    "read_ledger",
    "record",
    "record_running_build",
]

LEDGER_NAME = "data-format-ledger.json"
_SCHEMA = 1


@dataclass(frozen=True)
class LedgerEntry:
    high: int
    by: str = ""
    at: str = ""


@dataclass(frozen=True)
class Ledger:
    formats: dict[str, LedgerEntry] = field(default_factory=dict)

    read_failed: bool = False

    def require_readable(self) -> None:
        if self.read_failed:
            raise StoreUnreadableError(
                "The saved data format history could not be read. Try again."
            )

    def high(self, format_id: str) -> int:
        entry = self.formats.get(format_id)
        return entry.high if entry else 0

    def to_json(self) -> dict[str, object]:
        return {
            "version": _SCHEMA,
            "formats": {
                key: {"high": entry.high, "by": entry.by, "at": entry.at}
                for key, entry in sorted(self.formats.items())
            },
        }


def read_ledger(folder: Path) -> Ledger:
    """Keep readable entries for display but flag incomplete history as unsafe."""
    try:
        raw = read_json_strict(folder / LEDGER_NAME, {"formats": {}})
    except (StoreUnreadableError, RecursionError):
        return Ledger(read_failed=True)
    if not isinstance(raw, dict) or raw.get("version", _SCHEMA) != _SCHEMA:
        return Ledger(read_failed=True)
    formats_raw = raw.get("formats")
    if not isinstance(formats_raw, dict):
        return Ledger(read_failed=True)
    failed = False
    formats: dict[str, LedgerEntry] = {}
    for key, value in formats_raw.items():
        if not isinstance(value, dict):
            failed = True
            continue
        high = value.get("high")
        if not isinstance(high, int) or isinstance(high, bool) or high < 0:
            failed = True
            continue
        formats[key] = LedgerEntry(high, str(value.get("by") or ""), str(value.get("at") or ""))
    return Ledger(formats, read_failed=failed)


def _update(
    folder: Path, versions: dict[str, int], build: str, now: datetime | None, *, restore: bool
) -> Ledger:
    path = folder / LEDGER_NAME
    with guarded_write(path, require_lock=True):
        ledger = read_ledger(folder)
        ledger.require_readable()
        updated = dict(ledger.formats)
        stamp = (now or datetime.now(UTC)).isoformat(timespec="seconds")
        for key, version in versions.items():
            if restore or version > ledger.high(key):
                updated[key] = LedgerEntry(version, build, stamp)
        result = Ledger(updated)
        if result != ledger:
            write_json_atomic(path, result.to_json())
        return result


def record(
    folder: Path,
    formats: tuple[DataFormat, ...],
    build: str,
    *,
    now: datetime | None = None,
) -> Ledger:
    """Raise each of *formats* in *folder*'s ledger to at least its ``current``.

    Writes only when something went up, so an ordinary launch touches nothing.
    """
    versions = {fmt.id: fmt.current for fmt in formats}
    # Normal startup neither waits on a writer nor touches the lock files.
    current = read_ledger(folder)
    current.require_readable()
    if all(current.high(key) >= version for key, version in versions.items()):
        return current
    return _update(folder, versions, build, now, restore=False)


def lower(
    folder: Path,
    formats: dict[str, int],
    build: str,
    *,
    now: datetime | None = None,
) -> Ledger:
    """Set each of *formats* to exactly its given version -- the restore case.

    Called only after a saved copy was written back: those files are what the
    copy says they are, so the ledger must say so too, or the next "is it safe
    to go back?" would refuse for formats no longer on disk.
    """
    return _update(folder, formats, build, now, restore=True)


def ledger_folder(app_key: str) -> Path:
    """The data folder whose ledger *app_key*'s formats are recorded in."""
    from quill.core.release_catalog import data_dir

    return data_dir(app_key)


def record_running_build(app_key: str, version: str) -> None:
    """The one call an app makes at start-up. Never raises.

    The release catalogue resolves the app's actual data root; shared formats
    remain recorded only in the shared QUILL folder.
    """
    try:
        from quill.core.release_catalog import product

        folder = ledger_folder(app_key)
        wanted = product(app_key).data_location
        formats = tuple(f for f in formats_for(app_key) if f.location == wanted)
        if formats:
            record(folder, formats, f"{app_key} {version}".strip())
    except Exception:  # noqa: BLE001 - recording is never worth a failed launch
        return
