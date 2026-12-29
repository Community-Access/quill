"""Portable Radio library merge: explicit review, one file per device.

The folder contains a separate versioned interchange format so older QUILL or
Earshot clients ignore it. No listening or application settings travel here.
"""

from __future__ import annotations

import json
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from quill.core.storage import write_json_atomic
from quill.core.sync import guarded_membership_records as membership_wire
from quill.core.sync.radio_library_records import LibraryRow

FORMAT = "quill-radio-library/3"
DIRECTORY = "QUILL Radio Library"
_MAX_ROWS = 20000
_MAX_BYTES = 8 * 1024 * 1024
_MAX_TOTAL_BYTES = 32 * 1024 * 1024
_MAX_TOTAL_ROWS = 40000
_DEVICE = re.compile(r"^[a-f0-9]{16}$")
_KEY = re.compile(
    r"^(stations|playlists|guarded_stations|receivers|receiver_entries|cast_collections|cast_guarded_memberships):[a-f0-9]{64}$"
)


@dataclass(frozen=True, slots=True)
class Record:
    key: str
    revision: int
    writer: str
    row: LibraryRow | None

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "revision": self.revision,
            "writer": self.writer,
            "row": None if self.row is None else self.row.to_dict(),
        }

    @classmethod
    def from_dict(cls, raw: Any) -> Record:
        if not isinstance(raw, dict):
            raise ValueError("Unreadable shared record.")
        key, revision, writer = raw.get("key"), raw.get("revision"), raw.get("writer")
        if (
            not isinstance(key, str)
            or not _KEY.fullmatch(key)
            or type(revision) is not int
            or not 0 < revision < 2**53
            or not isinstance(writer, str)
            or not _DEVICE.fullmatch(writer)
            or "row" not in raw
        ):
            raise ValueError("Invalid shared record; nothing was replaced.")
        row = LibraryRow.from_dict(raw["row"])
        if raw["row"] is not None and (row is None or row.key != key):
            raise ValueError("Invalid shared address or identity; nothing was replaced.")
        return cls(key, revision, writer, row)


@dataclass(frozen=True, slots=True)
class Plan:
    before: dict[str, LibraryRow]
    previous: dict[str, dict[str, Record]]
    records: dict[str, Record]
    categories: frozenset[str]
    changes: tuple[str, ...]
    conflicts: tuple[str, ...]

    def local_changes(self) -> dict[str, LibraryRow | None]:
        return {
            key: record.row
            for key, record in self.records.items()
            if key.split(":", 1)[0] in self.categories and self.before.get(key) != record.row
        }


def _device_directory(folder: Path, directory_name: str = DIRECTORY) -> Path:
    if Path(directory_name).name != directory_name:
        raise ValueError("Invalid sync directory name.")
    path = folder / directory_name
    if path.is_symlink() or (path.exists() and (not path.is_dir() or _reparse(path.lstat()))):
        raise ValueError("Sharing folder is not an ordinary directory.")
    return path


def _reparse(info: os.stat_result) -> bool:
    return bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def _read_file(path: Path) -> bytes:
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or _reparse(info) or info.st_size > _MAX_BYTES:
        raise ValueError("A shared file is not a regular file or exceeds its size budget.")
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as handle:
        actual = os.fstat(handle.fileno())
        if (
            not stat.S_ISREG(actual.st_mode)
            or _reparse(actual)
            or (actual.st_dev, actual.st_ino) != (info.st_dev, info.st_ino)
        ):
            raise ValueError("A shared file changed while opening.")
        return handle.read(_MAX_BYTES + 1)


def read_devices(
    folder: Path, *, directory_name: str = DIRECTORY, format_id: str = FORMAT
) -> dict[str, dict[str, Record]]:
    directory = _device_directory(folder, directory_name)
    if not directory.exists():
        return {}
    results: dict[str, dict[str, Record]] = {}
    paths = sorted(directory.glob("*.json"))
    if len(paths) > 128:
        raise ValueError("Too many device files to sync safely.")
    total_bytes = total_rows = 0
    for path in paths:
        if not _DEVICE.fullmatch(path.stem):
            # Conflicted copies cannot silently be ignored or overwritten.
            raise ValueError("Unexpected shared device file; review the sharing folder first.")
        try:
            content = _read_file(path)
            total_bytes += len(content)
            if total_bytes > _MAX_TOTAL_BYTES:
                raise ValueError("Shared device files exceed the total size budget.")
            if len(content) > _MAX_BYTES:
                raise ValueError("Oversized shared device file.")
            raw = json.loads(content)
        except (UnicodeError, ValueError) as error:
            raise ValueError("A shared device file is damaged; nothing was replaced.") from error
        if (
            not isinstance(raw, dict)
            or raw.get("format") != format_id
            or raw.get("device") != path.stem
        ):
            raise ValueError("Unsupported shared format; update all devices before syncing.")
        rows = raw.get("records")
        if not isinstance(rows, list) or len(rows) > _MAX_ROWS:
            raise ValueError("Incomplete or oversized shared library.")
        total_rows += len(rows)
        if total_rows > _MAX_TOTAL_ROWS:
            raise ValueError("Shared device files exceed the total record budget.")
        records: dict[str, Record] = {}
        for value in rows:
            record = Record.from_dict(value)
            isolated = (directory_name, format_id) == (
                membership_wire.DIRECTORY,
                membership_wire.FORMAT,
            )
            if record.key.startswith(membership_wire.CATEGORY + ":") != isolated:
                raise ValueError(
                    "Guarded membership records belong only in their dedicated namespace."
                )
            if record.key in records:
                raise ValueError("Duplicate shared records; nothing was replaced.")
            records[record.key] = record
        results[path.stem] = records
    return results


def describe(row: LibraryRow | None) -> str:
    if row is None:
        return "item"
    if row.folder_marker:
        return f"Favorites folder {row.name}"
    if row.category == "receiver_entries":
        return f"{row.name}: {row.address}, {row.receiver_kind} receiver"
    if row.category == "receivers":
        return f"{row.name}: {row.address}, {row.frequency} MHz, {row.mode}"
    detail = f"{row.name}: {row.address}"
    if row.alias:
        detail += f", alias {row.alias}"
    if row.publisher:
        detail += f", publisher {row.publisher}"
    if row.title:
        detail += f", publisher title {row.title}"
    if row.folder:
        detail += f", folder {row.folder}"
    if row.pinned:
        detail += ", pinned"
    if row.source_url:
        detail += f", found on {row.source_url}"
    return detail


def preview(
    local: dict[str, LibraryRow],
    devices: dict[str, dict[str, Record]],
    device: str,
    categories: frozenset[str],
) -> Plan:
    if not _DEVICE.fullmatch(device):
        raise ValueError("Invalid sharing device.")
    if not categories or not categories <= {
        "stations",
        "playlists",
        "guarded_stations",
        "receivers",
        "receiver_entries",
        "cast_collections",
        "cast_guarded_memberships",
    }:
        raise ValueError("Choose what to share first.")
    own = devices.get(device, {})
    merged: dict[str, Record] = dict(own)
    changes: list[str] = []
    conflicts: list[str] = []
    keys = set(local) | set(own)
    for records in devices.values():
        keys.update(records)
    for key in sorted(keys):
        if key.split(":", 1)[0] not in categories:
            continue
        available = [records[key] for records in devices.values() if key in records]
        current = local.get(key)
        base = own.get(key)
        # First enrollment only contributes what exists locally. Never treat
        # an unknown row on a new device as a deletion.
        local_changed = current != (base.row if base else None)
        latest = max(available, key=lambda r: (r.revision, r.writer), default=None)
        simultaneous = latest is not None and (
            (local_changed and latest != base and latest.row != current)
            or any(
                item.revision == latest.revision and item.row != latest.row for item in available
            )
        )
        if local_changed:
            # A deliberate local edit is a candidate, not an automatic winner
            # until the user has approved this exact combined preview.
            chosen = Record(
                key, max((r.revision for r in available), default=0) + 1, device, current
            )
        elif latest is not None:
            chosen = (
                Record(key, latest.revision + 1, device, latest.row) if simultaneous else latest
            )
        else:
            continue
        if simultaneous:
            named = (
                current
                or chosen.row
                or (latest.row if latest else None)
                or (base.row if base else None)
            )
            action = "keep local edit" if local_changed else "latest device edit"
            conflicts.append(
                f"Conflict: {named.name if named else 'removed item'}; proposed {action}"
            )
        if chosen.row != current:
            detail = chosen.row or current
            action = "Remove locally" if chosen.row is None else "Add or update locally"
            changes.append(f"{action}: {describe(detail)}")
        if local_changed and current is not None:
            changes.append(f"Share {describe(current)}")
        elif local_changed:
            changes.append(f"Share removal: {base.row.name if base and base.row else 'item'}")
        if not 0 < chosen.revision < 2**53:
            raise ValueError("Shared revision limit reached; nothing was replaced.")
        merged[key] = chosen
    if len(merged) > _MAX_ROWS:
        raise ValueError("Shared library is too large; nothing will be replaced.")
    return Plan(dict(local), devices, merged, categories, tuple(changes), tuple(conflicts))


def publish(
    folder: Path,
    device: str,
    plan: Plan,
    *,
    directory_name: str = DIRECTORY,
    format_id: str = FORMAT,
) -> None:
    """Only run after preview approval. Re-read all exact device records."""
    if read_devices(folder, directory_name=directory_name, format_id=format_id) != plan.previous:
        raise ValueError("The shared library changed while reviewing it. Review again.")
    directory = _device_directory(folder, directory_name)
    directory.mkdir(parents=False, exist_ok=True)
    payload = {
        "format": format_id,
        "device": device,
        "records": [r.to_dict() for _, r in sorted(plan.records.items())],
    }
    if len(json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")) > _MAX_BYTES:
        raise ValueError("Shared records exceed the device-file budget.")
    write_json_atomic(directory / f"{device}.json", payload, base=folder)
