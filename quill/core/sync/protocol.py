"""Record-agnostic sync protocol (PRD 45).

The QuillSync framework is generic over an application's data: it never imports
a domain model. An application adapts its store to the :class:`RecordStore`
protocol -- three methods over opaque JSON-able record dicts -- and supplies a
:class:`MergeFn` that knows how to combine two versions of its own records.

This is the integration point every QUILL companion app (Beacon, Quill, Quill
Radio, Quill Cast) implements. The framework lives in this repo; each app's
adapter lives in its own repo (PRD 46.2).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol, runtime_checkable


@dataclass
class ManifestEntry:
    """One entity in a commit: either a tombstone or an encrypted blob ref."""

    entity_id: str
    entity_type: str  # e.g. "beacon", "settings", "station"
    tombstone: bool
    blob_hash: str
    wrapped_dek: str  # base64
    #: The blob this edit started from (the entity's previous synced version),
    #: so a receiving device can merge against a real common ancestor
    #: (review #2488). Empty when unknown; older devices neither write nor
    #: read it.
    base: str = ""
    #: 1 = the object was sealed with empty associated data (every entry before
    #: #4392); 2 = sealed with its entity type and id. Written by new devices;
    #: an older device ignores it, and an entry without it reads as 1.
    fmt: int = 1

    def to_dict(self) -> dict:
        return dict(self.__dict__)

    @classmethod
    def from_dict(cls, d: dict) -> ManifestEntry:
        # Only the known keys: a newer device's extra field must not stop every
        # pull on an older one, and a missing key is "not here yet" (KeyError,
        # which the readers already treat as a damaged commit).
        return cls(
            entity_id=d["entity_id"],
            entity_type=d["entity_type"],
            tombstone=bool(d["tombstone"]),
            blob_hash=d["blob_hash"],
            wrapped_dek=d["wrapped_dek"],
            base=str(d.get("base") or ""),
            fmt=int(d.get("fmt", 1)),
        )


@dataclass
class Commit:
    """An immutable, encrypted snapshot of the entities that changed."""

    commit_id: str
    parent: str | None
    message: str
    created: int
    device: str
    entries: list[ManifestEntry] = field(default_factory=list)
    #: HMAC of :meth:`signed_payload` under a key derived from the vault key
    #: (review #4392); empty on a commit written before the format had one.
    mac: str = ""

    def to_dict(self) -> dict:
        out = {
            "commit_id": self.commit_id,
            "parent": self.parent,
            "message": self.message,
            "created": self.created,
            "device": self.device,
            "entries": [e.to_dict() for e in self.entries],
        }
        if self.mac:
            out["mac"] = self.mac
        return out

    def signed_payload(self) -> bytes:
        """The bytes the MAC covers: every field but the MAC, canonically."""
        body = self.to_dict()
        body.pop("mac", None)
        return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode(
            "ascii"
        )

    @classmethod
    def from_dict(cls, d: dict) -> Commit:
        return cls(
            commit_id=d["commit_id"],
            parent=d.get("parent"),
            message=d.get("message", ""),
            created=d.get("created", 0),
            device=d.get("device", ""),
            entries=[ManifestEntry.from_dict(e) for e in d.get("entries", [])],
            mac=str(d.get("mac") or ""),
        )


@dataclass
class Conflict:
    """A two-version conflict for accessible review (PRD 23.5, 45.6).

    Generic over entity type; ``entity_id`` is the application's own id.
    """

    entity_id: str
    field: str
    local: str
    remote: str
    merged: str
    message: str


@runtime_checkable
class RecordStore(Protocol):
    """The contract an application store implements to be syncable.

    Records are opaque JSON-able dicts the framework never inspects (except to
    encrypt/decrypt). Returning ``None`` from ``get_record`` means the entity
    does not exist locally OR is in a deleted/trashed state that should sync
    as a tombstone (PRD 23.5).
    """

    def get_record(self, entity_id: str) -> dict | None: ...

    def put_record(self, entity_id: str, record: dict) -> None: ...

    def delete_record(self, entity_id: str) -> None: ...


#: Merge two versions of a record. ``local`` is None when the entity is new.
#: Returns the merged record plus a list of conflicts for accessible review.
#: A merge function that also takes a keyword ``base`` receives the common
#: ancestor record (or None when the engine does not know it) for a real
#: three-way merge (review #2488).
MergeFn = Callable[[dict | None, dict], "tuple[dict, list[Conflict]]"]


def default_merge(local: dict | None, remote: dict) -> tuple[dict, list[Conflict]]:
    """Remote-wins merge with no conflicts. The simplest correct policy.

    Adapters that need field-level or three-way merge supply their own
    :data:`MergeFn`; this is the fallback so a bare store is immediately
    syncable.
    """
    return remote, []
