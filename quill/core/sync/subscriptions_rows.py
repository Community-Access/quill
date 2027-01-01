"""The newest subscription and folder rows other devices wrote, and the doubtful ones.

Split from :mod:`quill.core.sync.subscriptions_sync` (GATE-11). A row that
cannot be read may still be *newer* than one that can: a damaged follow written
after an unfollow. Skipping it in silence let the older unfollow win, so this
pass also says which ids are in doubt, and a removal of one of those waits
until the doubt is gone. Earshot holds the same rows back.

Two rows of the same instant are settled as Earshot settles them: a removal
first, then the higher device id, so both apps reach the same answer.

wx-free, strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from quill.core.sync.places_fields import parse_instant, valid_addresses

__all__ = ["Incoming", "IncomingRows", "newest_rows"]


@dataclass(slots=True)
class Incoming:
    row: dict[str, Any]
    device: str
    instant: datetime
    #: Whether the file this row came from shares folders at all. An empty
    #: folder list from one that does not says nothing about folders.
    shares_folders: bool = False
    device_id: str = ""

    @property
    def deleted(self) -> bool:
        return bool(self.row.get("deleted"))

    def beats(self, other: Incoming | None) -> bool:
        if other is None:
            return True
        return (self.instant, self.deleted, self.device_id) > (
            other.instant,
            other.deleted,
            other.device_id,
        )


@dataclass(slots=True)
class IncomingRows:
    best: dict[str, Incoming] = field(default_factory=dict)
    #: Ids with an unreadable row: the latest time one claims, or None when
    #: even the time cannot be read.
    doubtful: dict[str, datetime | None] = field(default_factory=dict)

    def doubts(self, record_id: str, instant: datetime) -> bool:
        """Whether a removal of *record_id* at *instant* may be out of date."""
        if record_id not in self.doubtful:
            return False
        bad = self.doubtful[record_id]
        return bad is None or instant <= bad


def _readable(entity_id: str, row: dict[str, Any]) -> bool:
    if entity_id.startswith("sub:"):
        return valid_addresses(row)
    return bool(row.get("deleted")) or (
        isinstance(row.get("name"), str) and bool(row["name"].strip())
    )


def newest_rows(others: list[Any]) -> IncomingRows:
    """For each subscription or folder id, the newest row across other devices."""
    from quill.core.sync.listening_places import spoken_device

    found = IncomingRows()
    for device_file in others:
        rows = [
            row
            for row in getattr(device_file, "raw_records", []) or []
            if isinstance(row, dict) and str(row.get("id", "")).startswith(("sub:", "folder:"))
        ]
        name = spoken_device(device_file)
        shares_folders = any(str(row["id"]).startswith("folder:") for row in rows)
        for row in rows:
            entity_id = str(row["id"])
            instant = parse_instant(row.get("updated_at"))
            if instant is None or not _readable(entity_id, row):
                known = found.doubtful.get(entity_id, instant)
                found.doubtful[entity_id] = (
                    None if known is None or instant is None else max(known, instant)
                )
                continue
            item = Incoming(dict(row), name, instant, shares_folders, str(device_file.device))
            if item.beats(found.best.get(entity_id)):
                found.best[entity_id] = item
    return found
