"""Explicit local saved receiver identities, distinct from a discovery cache.

Connection, tuning and other session permissions are never part of this store.
Only a public HTTPS origin can be saved. A live directory listing takes priority
when available; reconstructing a saved listing never grants guest access.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from quill.core.file_lock import serialized_write
from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverCache,
    ReceiverType,
    RemoteReceiver,
    normalize_receivers,
)
from quill.core.storage import StoreUnreadableError, read_json_strict, write_json_atomic

SOURCE = "Saved public receiver"
_FILENAME = "radio_saved_receivers.json"


@dataclass(frozen=True, slots=True)
class SavedReceiver:
    address: str
    name: str
    receiver_type: ReceiverType

    @property
    def identity(self) -> str:
        return self.address.casefold()

    def to_dict(self) -> dict[str, str]:
        return {
            "address": self.address,
            "name": self.name,
            "receiver_type": self.receiver_type.value,
        }

    @classmethod
    def from_dict(cls, raw: object) -> SavedReceiver | None:
        from quill.core.sync.radio_library_records import public_url

        if not isinstance(raw, dict) or set(raw) != {"address", "name", "receiver_type"}:
            return None
        address = public_url(raw.get("address"), receiver=True)
        name = raw.get("name")
        kind_name = raw.get("receiver_type")
        if not isinstance(kind_name, str):
            return None
        try:
            kind = ReceiverType(kind_name)
        except (TypeError, ValueError):
            return None
        if (
            not address
            or not isinstance(name, str)
            or not name.strip()
            or not name.isprintable()
            or len(name) > 180
        ):
            return None
        return cls(address, name, kind)

    def for_display(self) -> RemoteReceiver:
        return RemoteReceiver(
            identity=self.identity,
            name=self.name,
            location="",
            country="",
            receiver_type=self.receiver_type,
            address=self.address,
            website=self.address,
            source=SOURCE,
            access=ReceiverAccess.UNKNOWN,
        )


def load_saved_receivers(data_dir: Path) -> tuple[SavedReceiver, ...]:
    raw = read_json_strict(
        data_dir / _FILENAME,
        {"version": 1, "receivers": []},
        expected_type=dict,
    )
    if set(raw) != {"version", "receivers"} or raw.get("version") != 1:
        raise ValueError("Saved receiver data uses an unsupported format.")
    entries = raw.get("receivers")
    if not isinstance(entries, list) or len(entries) > 4000:
        raise ValueError("Saved receiver data is invalid.")
    rows: list[SavedReceiver] = []
    for item in entries:
        row = SavedReceiver.from_dict(item)
        if row is None or any(other.identity == row.identity for other in rows):
            raise ValueError("Saved receiver data is damaged; nothing was replaced.")
        rows.append(row)
    return tuple(rows)


def save_saved_receivers(
    data_dir: Path,
    entries: tuple[SavedReceiver, ...],
    *,
    expected: tuple[SavedReceiver, ...],
) -> None:
    if len(entries) > 4000 or len({row.identity for row in entries}) != len(entries):
        raise ValueError("Saved receiver identities are ambiguous or too numerous.")
    if any(SavedReceiver.from_dict(entry.to_dict()) != entry for entry in entries):
        raise ValueError("Only validated public receiver origins may be saved.")
    target = data_dir / _FILENAME
    with serialized_write(target):
        if load_saved_receivers(data_dir) != expected:
            raise ValueError("Saved receiver identities changed. Review them again.")
        write_json_atomic(target, {"version": 1, "receivers": [e.to_dict() for e in entries]})


def remember_receiver(data_dir: Path, receiver: RemoteReceiver) -> bool:
    """Save one explicitly selected identity; refuse session-only bridge metadata."""
    if getattr(receiver, "bridge_initial", None) is not None:
        return False
    row = SavedReceiver.from_dict({
        "address": receiver.address,
        "name": receiver.name,
        "receiver_type": receiver.receiver_type.value,
    })
    if row is None:
        return False
    try:
        rows = load_saved_receivers(data_dir)
        entries = tuple(item for item in rows if item.identity != row.identity) + (row,)
        save_saved_receivers(data_dir, entries, expected=rows)
    except (OSError, ValueError, StoreUnreadableError):
        return False
    return True


def forget_receiver(data_dir: Path, identity: str) -> bool:
    try:
        rows = load_saved_receivers(data_dir)
        entries = tuple(item for item in rows if item.identity != identity.casefold())
        if entries == rows:
            return False
        save_saved_receivers(data_dir, entries, expected=rows)
    except (OSError, ValueError, StoreUnreadableError):
        return False
    return True


def saved_receivers_for_display(data_dir: Path) -> tuple[RemoteReceiver, ...]:
    try:
        return tuple(row.for_display() for row in load_saved_receivers(data_dir))
    except (OSError, ValueError, StoreUnreadableError):
        # A damaged local saved-list file must never be overwritten or prevent
        # the independent live discovery directory from opening.
        return ()


def without_saved_receivers(cache: ReceiverCache) -> ReceiverCache:
    """Saved-only rows are never copied into the rebuildable discovery cache."""
    return replace(cache, receivers=tuple(row for row in cache.receivers if row.source != SOURCE))


def merge_saved_receivers(data_dir: Path, cache: ReceiverCache) -> ReceiverCache:
    discovery = without_saved_receivers(cache)
    return replace(
        discovery,
        receivers=normalize_receivers((
            *discovery.receivers,
            *saved_receivers_for_display(data_dir),
        )),
    )
