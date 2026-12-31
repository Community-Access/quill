"""Followed public OPML sources through Cast's existing chosen sync folder.

This subfolder is isolated from Listening Places records so old Cast/Earshot
clients cannot discard new collection records when they rewrite positions.
No cache, feed contents, podcast subscription, audio or history is touched.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from quill.core.file_lock import serialized_write
from quill.core.sync.cast_collection_device import claim_device_identity, device_identity
from quill.core.sync.cast_collection_merge import Plan, preview, publish, read_devices
from quill.core.sync.cast_collection_records import LibraryRow, _key

DIRECTORY = "QUILL Cast Collections"
FORMAT = "quill-cast-collections/1"
_CATEGORY = "cast_collections"
_ALLOWED_FIELDS = frozenset({
    "url",
    "name",
    "publisher",
    "title",
    "custom_name",
    "folder",
    "pinned",
    "pin_order",
})


def _read_registry(base: Path) -> tuple[Any, ...]:
    from quill.core.podcasts import followed_collections as collections
    from quill.core.public_collection import MAX_BYTES

    rows = collections.load(base)
    try:
        with (base / collections.REGISTRY).open("rb") as handle:
            content = handle.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            raise ValueError("Collection registry is too large.")
        raw = json.loads(content)
    except FileNotFoundError:
        raw = {"version": 1, "collections": []}
    if (
        not isinstance(raw, dict)
        or set(raw) != {"version", "collections"}
        or not isinstance(raw.get("collections"), list)
        or raw.get("version") != 1
    ):
        raise ValueError("Collection registry contains unsupported fields.")
    entries = raw["collections"]
    if len(entries) != len(rows) or any(
        not isinstance(entry, dict) or set(entry) - _ALLOWED_FIELDS for entry in entries
    ):
        raise ValueError("Collection registry contains unsupported fields; keep it unchanged.")
    for entry, row in zip(entries, rows, strict=True):
        if any(getattr(row, key, None) != value for key, value in entry.items()):
            raise ValueError("Collection registry changed during reading.")
    return rows


def _collect(rows: tuple[Any, ...]) -> dict[str, LibraryRow]:
    result: dict[str, LibraryRow] = {}
    for entry in rows:
        row = LibraryRow.from_dict({
            "category": _CATEGORY,
            "address": entry.url,
            "name": entry.name,
            "alias": entry.custom_name,
            "publisher": entry.publisher,
            "title": entry.title,
            "folder": entry.folder,
            "pinned": entry.pinned,
            "order": len(result),
            "pin_order": max(0, entry.pin_order),
        })
        if row is not None:
            if row.key in result:
                raise ValueError("Duplicate collection identities.")
            result[row.key] = row
    return result


def _apply(local: tuple[Any, ...], plan: Plan) -> list[Any]:
    from quill.core.podcasts.followed_collections import MAX_COLLECTIONS, Collection
    from quill.core.public_collection import portable_address

    current = _collect(local)
    selected = {record.address for record in current.values()}
    retained = [r.row for r in plan.records.values() if r.row is not None]
    if any(not portable_address(row.address) for row in retained):
        raise ValueError("A shared collection source is not portable.")
    shared = [
        Collection(
            name=row.name,
            url=row.address,
            publisher=row.publisher,
            title=row.title,
            custom_name=row.alias,
            folder=row.folder,
            pinned=row.pinned,
            pin_order=row.pin_order if row.pinned else -1,
        )
        for row in sorted(retained, key=lambda r: (r.order, r.key))
    ]
    iterator = iter(shared)
    output = []
    for existing in local:
        if existing.url in selected:
            replacement = next(iterator, None)
            if replacement is not None:
                output.append(replacement)
        else:
            output.append(existing)
    output.extend(iterator)
    if len(output) > MAX_COLLECTIONS or len({row.url for row in output}) != len(output):
        raise ValueError("Collection merge would exceed the registry limit or duplicate a source.")
    return output


def sync_collections(
    base: Path,
    folder: Path,
    *,
    prefer_local: bool = False,
) -> tuple[str, bool]:
    """One manual opt-in Sync Now pass. Hold conflicts unless expressly chosen.

    The boolean means a problem needs attention, not that sync completed.
    """
    from quill.core.podcasts import followed_collections as collections
    from quill.core.public_collection import lockable_path

    local_applied = False
    try:
        chosen = folder.resolve(strict=True)
        local_base = base.resolve()
        if chosen == local_base or chosen in local_base.parents or local_base in chosen.parents:
            return "Choose a separate folder, not the local QUILL data folder.", True
        if not chosen.is_dir():
            return "The chosen collection sync folder is unavailable.", True
        stat_before = chosen.stat()
        target = lockable_path(base, base / collections.REGISTRY)
        with serialized_write(target, timeout_s=0.2):
            local = _read_registry(base)
        device = device_identity(base)
        local_rows = _collect(local)
        devices = read_devices(chosen, directory_name=DIRECTORY, format_id=FORMAT)
        skipped_keys = {_key(_CATEGORY, entry.url) for entry in local} - set(local_rows)
        if any(key in records for records in devices.values() for key in skipped_keys):
            return (
                "A known collection became nonportable; review its local metadata before syncing.",
                True,
            )
        plan = preview(
            local_rows,
            devices,
            device,
            frozenset({_CATEGORY}),
        )
        if plan.conflicts and not prefer_local:
            named = " ".join(plan.conflicts[:5])
            return (
                f"Collections were not changed: {len(plan.conflicts)} conflicts need review. "
                f"{named} Review both devices, then choose the local-edit resolution "
                "for the next Sync Now if appropriate.",
                True,
            )
        if read_devices(chosen, directory_name=DIRECTORY, format_id=FORMAT) != plan.previous:
            return "The collection sync folder changed. Try Sync Now again.", True
        stat_now = chosen.stat()
        if (stat_before.st_dev, stat_before.st_ino) != (stat_now.st_dev, stat_now.st_ino):
            return "The collection sync folder was replaced. Choose it again.", True
        claim_device_identity(base, device)
        with serialized_write(target, timeout_s=0.2):
            if _read_registry(base) != local:
                return "Your followed collections changed during sync. Try Sync Now again.", True
            if plan.local_changes():
                updated = _apply(local, plan)
                collections._save_registry(base, updated)
                local_applied = True
        final_stat = chosen.stat()
        if (stat_before.st_dev, stat_before.st_ino) != (final_stat.st_dev, final_stat.st_ino):
            raise ValueError("The chosen folder changed.")
        publish(chosen, device, plan, directory_name=DIRECTORY, format_id=FORMAT)
    except Exception:  # malformed/locked/shared-folder failures never become an empty library
        if local_applied:
            return (
                "Reviewed collection changes were kept locally, but the shared file was not "
                "confirmed. Try Sync Now again when the folder is available."
            ), True
        return (
            "Collections could not sync safely. Check the shared folder and try again.",
            True,
        )
    details = f"Collections synced; {len(plan.local_changes())} local changes."
    if plan.conflicts:
        details += f" {len(plan.conflicts)} conflicts resolved using the selected policy."
    skipped = len(local) - len(local_rows)
    if skipped:
        details += f" {skipped} nonportable source(s) stayed here."
    return details, False
