"""Generic QuillSync engine (PRD 45): git-like, E2E encrypted, BYO remote.

A commit is an immutable, encrypted snapshot of the entities that changed,
linked to a parent commit. Push copies local commits to a remote; pull applies
remote commits not yet local, in parent order. Merge is delegated to the
application's :class:`~quillsync.protocol.MergeFn`, so the framework stays
record-agnostic -- Beacon, Quill settings, Quill Radio stations, and Quill Cast
episodes all use the same engine with their own adapter and merge function.

Pure logic over a :class:`~quillsync.protocol.RecordStore`; wx-free and
unit-testable. Nothing here touches the network or any domain model.
"""

from __future__ import annotations

import inspect
import json
import logging
import os
import time
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidTag

from quill.core.error_codes import CodedError
from quill.core.storage import write_bytes_atomic
from quill.core.sync import authenticity, crypto
from quill.core.sync.protocol import (
    Commit,
    Conflict,
    ManifestEntry,
    MergeFn,
    RecordStore,
    default_merge,
)
from quill.core.sync.transports import Transport

logger = logging.getLogger(__name__)

#: ``Conflict.field`` for a remote delete that lost to a newer local edit.
TOMBSTONE_CONFLICT_FIELD = "deleted"


class SyncEngine:
    """Local-first sync over a RecordStore with a vault key."""

    def __init__(
        self,
        store: RecordStore,
        vault: crypto.VaultKey,
        *,
        device: str,
        data_dir: str | Path,
        merge_fn: MergeFn | None = None,
        entity_type: str = "record",
    ) -> None:
        self.store = store
        self.vault = vault
        self.device = device
        self.entity_type = entity_type
        self.merge_fn = merge_fn or default_merge
        self._merge_takes_base = _accepts_base(self.merge_fn)
        self.data_dir = Path(data_dir)
        (self.data_dir / "sync" / "objects").mkdir(parents=True, exist_ok=True)
        self.log_path = self.data_dir / "sync" / "log.jsonl"
        # entity id -> newest logged edit time, rebuilt at the start of each pull
        self._edited_ms: dict[str, int] = {}
        #: Sentences about commits the last pull refused (review #4392), for
        #: the caller to speak and braille; empty when nothing was refused.
        self.refused: list[str] = []

    # -- local commit log ----------------------------------------------------

    def _read_log(self) -> list[Commit]:
        if not self.log_path.exists():
            return []
        out = []
        for line in self.log_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                out.append(Commit.from_dict(json.loads(line)))
            except (ValueError, KeyError, TypeError, AttributeError):
                # A crash mid-append leaves a torn last line; one bad line must
                # not stop head/commit/push/pull for good (review #2489).
                logger.warning("sync log: skipped an unreadable line in %s", self.log_path)
        return out

    def _append_log(self, commit: Commit) -> None:
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(commit.to_dict()) + "\n")

    def head(self) -> str | None:
        log = self._read_log()
        return log[-1].commit_id if log else None

    def _local_object_path(self, blob_hash: str) -> Path:
        return self.data_dir / "sync" / "objects" / blob_hash

    # -- commit --------------------------------------------------------------

    def commit(self, message: str, entity_ids: list[str]) -> Commit:
        """Snapshot the given entities into an encrypted commit.

        An entity whose ``get_record`` returns None is sent as a tombstone, so
        a delete/trash on one device propagates as recoverable Trash on others
        (PRD 23.5) rather than an instant destroy.
        """
        entries: list[ManifestEntry] = []
        synced = self._synced_versions()
        for eid in entity_ids:
            record = self.store.get_record(eid)
            if record is None:
                entries.append(ManifestEntry(eid, self.entity_type, True, "", ""))
                continue
            dek = crypto.new_dek()
            aad = crypto.object_aad(self.entity_type, eid, crypto.OBJECT_FORMAT)
            blob = crypto.encrypt_json(dek, record, aad)
            blob_hash = crypto.object_hash(blob)
            write_bytes_atomic(self._local_object_path(blob_hash), blob)
            entries.append(
                ManifestEntry(
                    eid,
                    self.entity_type,
                    False,
                    blob_hash,
                    crypto._b64(crypto.wrap_dek(self.vault, dek)),
                    base=synced.get(eid, ("", ""))[0],
                    fmt=crypto.OBJECT_FORMAT,
                )
            )
        commit = Commit(
            commit_id=_new_id("cmt"),
            parent=self.head(),
            message=message,
            created=_now_ms(),
            device=self.device,
            entries=entries,
        )
        authenticity.sign(self.vault, commit)
        self._append_log(commit)
        authenticity.mark_upgraded(self.data_dir)
        return commit

    # -- push / pull ----------------------------------------------------------

    def push(self, transport: Transport) -> int:
        """Copy local commits (and their blobs) not on the remote. Returns count."""
        pushed = 0
        for commit in self._read_log():
            if transport.has_commit(commit.commit_id):
                continue
            for e in commit.entries:
                if e.tombstone:
                    continue
                if not transport.has_object(e.blob_hash):
                    blob = self._local_object_path(e.blob_hash).read_bytes()
                    transport.write_object(e.blob_hash, blob)
            transport.write_commit(commit)
            pushed += 1
        return pushed

    def pull(self, transport: Transport) -> tuple[int, list[Conflict]]:
        """Apply remote commits not local, in parent order. Returns (count, conflicts)."""
        local_ids = {c.commit_id for c in self._read_log()}
        remote_ids = set(transport.list_commit_ids())
        new_ids = remote_ids - local_ids
        ordered = self._order_commits(transport, new_ids)
        conflicts: list[Conflict] = []
        applied = 0
        refused = 0
        self.refused = []
        self._edited_ms = self._last_edit_times()
        # Review #4392: which new commits this vault signed, and whether the
        # folder is past the point where an unsigned one is acceptable.
        commits = {cid: transport.read_commit(cid) for cid in ordered}
        verified = {
            cid
            for cid, commit in commits.items()
            if commit is not None and authenticity.verifies(self.vault, commit, cid)
        }
        upgraded = bool(verified) or authenticity.is_upgraded(self.data_dir)
        vouched = (
            authenticity.vouched_ancestors(transport, verified, new_ids) if upgraded else set()
        )
        for cid in ordered:
            commit = commits[cid]
            if commit is None:
                continue
            signed_ok = cid in verified
            if (commit.mac and not signed_ok) or (
                upgraded and not signed_ok and cid not in vouched
            ):
                logger.warning("sync: refused commit %s: it does not verify", cid)
                refused += 1
                continue
            try:
                opened = [self._open_entry(transport, entry) for entry in commit.entries]
            except (OSError, ValueError):
                # An object another machine is still uploading, or one named by
                # a bad hash: leave this commit out of the log so the next sync
                # tries it again, and carry on with the rest.
                logger.warning("sync: commit %s is not complete here yet", cid)
                continue
            except _Unverified:
                logger.warning("sync: refused commit %s: an object does not verify", cid)
                refused += 1
                continue
            for entry, remote_record in zip(commit.entries, opened, strict=True):
                conflicts.extend(self._apply_entry(transport, entry, commit.created, remote_record))
            self._append_log(commit)
            self._note_edits(self._edited_ms, commit)
            applied += 1
        if verified:
            authenticity.mark_upgraded(self.data_dir)
        if refused:
            self.refused.append(authenticity.refused_sentence(refused))
        return applied, conflicts

    # -- newest wins: a delete never beats a newer edit (review #2489) ---------

    @staticmethod
    def _note_edits(edited_ms: dict[str, int], commit: Commit) -> None:
        for entry in commit.entries:
            if not entry.tombstone:
                edited_ms[entry.entity_id] = max(edited_ms.get(entry.entity_id, 0), commit.created)

    def _last_edit_times(self) -> dict[str, int]:
        """Entity id -> ``created`` of the newest logged commit that wrote it.

        The log is the one clock every device shares the meaning of: a commit's
        ``created`` is when its device recorded the change, and the callers
        commit local edits before they pull. A record's own modified field is
        the adapter's business and opaque here.
        """
        edited_ms: dict[str, int] = {}
        for commit in self._read_log():
            self._note_edits(edited_ms, commit)
        return edited_ms

    def _order_commits(self, transport: Transport, ids: set[str]) -> list[str]:
        # Walk each new commit's parent chain until we hit a known commit.
        # Iterative (an explicit stack), so a long history never hits the
        # recursion limit; each commit is read once.
        ordered: list[str] = []
        visited: set[str] = set()
        parents: dict[str, str | None] = {}

        def parent_of(cid: str) -> str | None:
            if cid not in parents:
                commit = transport.read_commit(cid)
                parents[cid] = commit.parent if commit else None
            return parents[cid]

        for start in sorted(ids):
            stack = [start]
            while stack:
                cid = stack[-1]
                if cid in visited or cid not in ids:
                    stack.pop()
                    continue
                parent = parent_of(cid)
                if parent and parent in ids and parent not in visited and parent not in stack:
                    stack.append(parent)
                    continue
                stack.pop()
                visited.add(cid)
                ordered.append(cid)
        return ordered

    def _open_entry(self, transport: Transport, entry: ManifestEntry) -> dict | None:
        """Read and decrypt an entry's object, before anything is applied.

        Every object of a commit is opened first, so a commit with one bad
        object changes nothing rather than half of what it carries. Raises
        OSError/ValueError for an object not here yet, :class:`_Unverified`
        for one that is here but is not the object the manifest names.
        """
        if entry.tombstone:
            return None
        blob = transport.read_object(entry.blob_hash)
        if crypto.object_hash(blob) != entry.blob_hash:
            raise _Unverified(entry.blob_hash)
        try:
            dek = crypto.unwrap_dek(self.vault, crypto._unb64(entry.wrapped_dek))
            aad = crypto.object_aad(entry.entity_type, entry.entity_id, entry.fmt)
            return crypto.decrypt_json(dek, blob, aad)
        except (InvalidTag, ValueError) as error:
            raise _Unverified(entry.blob_hash) from error

    def _apply_entry(
        self,
        transport: Transport,
        entry: ManifestEntry,
        deleted_at: int = 0,
        remote_record: dict | None = None,
    ) -> list[Conflict]:
        if entry.tombstone:
            edited_at = self._edited_ms.get(entry.entity_id, 0)
            if edited_at > deleted_at and self.store.get_record(entry.entity_id) is not None:
                # Edited here after it was deleted there: keep it, and say so.
                return [
                    Conflict(
                        entity_id=entry.entity_id,
                        field=TOMBSTONE_CONFLICT_FIELD,
                        local="Changed on this device",
                        remote="Deleted on another device",
                        merged="Kept this device's version",
                        message=(
                            "Deleted on another device, but changed on this one afterwards. "
                            "This device's version was kept."
                        ),
                    )
                ]
            self.store.delete_record(entry.entity_id)
            return []
        if remote_record is None:
            remote_record = self._open_entry(transport, entry) or {}
        local_record = self.store.get_record(entry.entity_id)
        if self._merge_takes_base:
            base = self._base_record(transport, entry) if local_record is not None else None
            merge: Any = self.merge_fn
            merged, conflicts = merge(local_record, remote_record, base=base)
        else:
            merged, conflicts = self.merge_fn(local_record, remote_record)
        self.store.put_record(entry.entity_id, merged)
        return list(conflicts)

    # -- merge base (review #2488) -------------------------------------------

    def _synced_versions(self) -> dict[str, tuple[str, str]]:
        """Entity id -> (blob hash, wrapped DEK) of its newest logged version.

        The log holds this device's commits and every commit it pulled, in
        the order they happened here, so the newest entry for an entity is
        the version both sides last agreed on: the base of the next edit.
        """
        versions: dict[str, tuple[str, str]] = {}
        for commit in self._read_log():
            for entry in commit.entries:
                if entry.tombstone:
                    versions.pop(entry.entity_id, None)
                else:
                    versions[entry.entity_id] = (entry.blob_hash, entry.wrapped_dek)
        return versions

    def _base_record(self, transport: Transport, entry: ManifestEntry) -> dict | None:
        """The record the remote edit started from, when this device has it."""
        if not entry.base:
            return None
        known = next(
            (
                e
                for commit in self._read_log()
                for e in commit.entries
                if e.blob_hash == entry.base and not e.tombstone
            ),
            None,
        )
        if known is None:
            return None
        try:
            local_copy = self._local_object_path(entry.base)
            blob = (
                local_copy.read_bytes()
                if local_copy.exists()
                else transport.read_object(entry.base)
            )
            if crypto.object_hash(blob) != entry.base:
                return None
            dek = crypto.unwrap_dek(self.vault, crypto._unb64(known.wrapped_dek))
            aad = crypto.object_aad(known.entity_type, known.entity_id, known.fmt)
            base = crypto.decrypt_json(dek, blob, aad)
        except (OSError, ValueError, InvalidTag):
            return None  # no base is a safe answer: the merge is only more cautious
        return base if isinstance(base, dict) else None


class _Unverified(CodedError):
    """An object is present but is not the one its manifest entry names."""

    code = "QUILL-SYNC-OBJECT-UNVERIFIED"


def _accepts_base(merge_fn: MergeFn) -> bool:
    try:
        return "base" in inspect.signature(merge_fn).parameters
    except (TypeError, ValueError):
        return False


def _now_ms() -> int:
    return int(time.time() * 1000)


def _new_id(prefix: str) -> str:
    return f"{prefix}_{os.urandom(8).hex()}"
