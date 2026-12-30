"""Explicit Cast-only membership sync in its own versioned folder.

Never sync episodes, enclosures, files, positions, permissions or ordinary
subscriptions. New incoming records are inert pending memberships; only a
separate explicit feed refresh can fetch episodes. Deletions remove membership
but retain local episode positions and downloads for recovery.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from quill.core.podcasts import public_collection_library as store
from quill.core.sync import guarded_membership_records as wire
from quill.core.sync.cast_collection_device import claim_device_identity, device_identity
from quill.core.sync.cast_collection_merge import Plan, Record, preview, publish, read_devices
from quill.core.sync.cast_collection_records import LibraryRow

DIRECTORY = wire.DIRECTORY
FORMAT = wire.FORMAT


def _collect(snapshot: store.Snapshot) -> dict[str, LibraryRow]:
    result: dict[str, LibraryRow] = {}
    for show in snapshot.shows:
        row = wire.parse({
            "category": wire.CATEGORY,
            "address": show.feed_url,
            "source_url": show.public_collection_source_url,
            "name": wire.safe_title(show.title),
        })
        if row is None:
            # Never interpret a local record outside the portable subset as a
            # deletion. Hold the category rather than publishing false tombstones.
            raise ValueError("A local membership is not portable; nothing was changed.")
        if row.key in result:
            raise ValueError("Duplicate guarded membership identities.")
        result[row.key] = row
    return result


def _read(folder: Path) -> dict[str, dict[str, Record]]:
    devices = read_devices(folder, directory_name=DIRECTORY, format_id=FORMAT)
    prefix = wire.CATEGORY + ":"
    if any(not key.startswith(prefix) for records in devices.values() for key in records):
        raise ValueError("Unexpected record category in the guarded membership folder.")
    return devices


def _apply(base: Path, snapshot: store.Snapshot, plan: Plan) -> store.Snapshot:
    current = _collect(snapshot)
    active = {show.id: show for show in snapshot.shows}
    archived = {show.id: show for show in snapshot.retired}
    for key, row in plan.local_changes().items():
        if row is None:
            previous = current[key]
            identifier = store.show_id(previous.source_url, previous.address)
            removed = active.pop(identifier)
            if not removed.pending:
                archived[identifier] = removed
            continue
        incoming = store.pending_show(row.source_url, row.address, row.name)
        existing = active.get(incoming.id)
        if existing is None:
            # Even if we have an old local archive, keep the received membership
            # inert. Only an explicit reviewed Refresh may reactivate its episodes.
            active[incoming.id] = incoming
        elif row.name != wire.FALLBACK:
            active[incoming.id] = replace(existing, title=row.name)
    if len({row.feed_url for row in active.values()}) != len(active):
        raise ValueError(
            "Two publishers supplied the same feed; review the memberships before syncing."
        )
    return store._commit(base, snapshot, tuple(active.values()), retired=tuple(archived.values()))


def sync_memberships(base: Path, folder: Path, *, prefer_local: bool = False) -> tuple[str, bool]:
    """Run one manual Sync Now; hold all conflicts unless expressly resolved locally."""
    applied = False
    try:
        chosen = folder.resolve(strict=True)
        local = base.resolve()
        if chosen == local or chosen in local.parents or local in chosen.parents:
            return "Choose a separate folder, not the local QUILL data folder.", True
        if not chosen.is_dir():
            return "The chosen guarded membership sync folder is unavailable.", True
        before = chosen.stat()
        snapshot = store.load(base)
        device = device_identity(base)
        plan = preview(_collect(snapshot), _read(chosen), device, frozenset({wire.CATEGORY}))
        if plan.conflicts and not prefer_local:
            return (
                f"Guarded memberships were not changed: {len(plan.conflicts)} conflicts "
                "need review. "
                + " ".join(plan.conflicts[:5])
                + " Review both devices, then choose the local-edit resolution "
                "for the next Sync Now.",
                True,
            )
        if _read(chosen) != plan.previous:
            return "The guarded membership sync folder changed. Try Sync Now again.", True
        now = chosen.stat()
        if (before.st_dev, before.st_ino) != (now.st_dev, now.st_ino):
            return "The guarded membership sync folder was replaced. Choose it again.", True
        claim_device_identity(base, device)
        updated = _apply(base, snapshot, plan)
        applied = updated != snapshot
        # Recheck exact remote contents and directory before publishing.
        now = chosen.stat()
        if (before.st_dev, before.st_ino) != (now.st_dev, now.st_ino):
            raise ValueError("The guarded membership sync folder changed.")
        publish(chosen, device, plan, directory_name=DIRECTORY, format_id=FORMAT)
    except Exception:  # fail closed on corrupt data, locked store or redirected sharing folder
        if applied:
            return (
                "Reviewed membership changes were kept locally, but the shared file was not "
                "confirmed. Try Sync Now again when the folder is available.",
                True,
            )
        return (
            "Guarded memberships could not sync safely. Review the shared folder and try again.",
            True,
        )
    pending = sum(show.pending for show in updated.shows)
    details = f"Guarded memberships synced; {len(plan.local_changes())} local changes."
    if pending:
        details += f" {pending} need an explicit feed refresh before episodes are available."
    if plan.conflicts:
        details += f" {len(plan.conflicts)} conflicts resolved using the selected policy."
    return details, False
