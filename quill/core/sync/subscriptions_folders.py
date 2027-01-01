"""Folders through Listening Places: made, renamed, moved and removed anywhere.

Split from :mod:`quill.core.sync.subscriptions_sync` (GATE-11). A ``folder:``
record carries a name and its parent; the newest row wins, as for everything
else in the file.

* A folder removed here leaves a tombstone, so an older row elsewhere does not
  bring it back; a *newer* row does, because somebody is still using it.
* A folder removed elsewhere is removed here by moving what is in it up one
  level. Nothing is ever unfollowed.
* Parents are handled before the folders in them at any depth, and a move that
  would put a folder inside itself is left alone.

wx-free, strict-typed.
"""

from __future__ import annotations

from typing import Any

from quill.core.sync.places_fields import parse_instant
from quill.core.sync.subscriptions_rows import Incoming, IncomingRows
from quill.core.sync.subscriptions_state import fingerprint, folder_record_id

__all__ = [
    "apply_folder_removals",
    "apply_folders",
    "folder_rows",
    "notice_folder_changes",
    "record_names",
]

_KNOWN = {"id", "kind", "name", "parent", "updated_at", "deleted"}


def _core(folder: Any) -> dict[str, Any]:
    return {"name": folder.name, "parent": folder.parent_folder_id or ""}


def record_names(library: Any, state: dict[str, Any]) -> dict[str, str]:
    """For each local folder id, the one record id it is shared under.

    The id another device gave it, when it came from one, so a round trip does
    not rename it. When two devices each made a folder of the same name, both
    settle on the same id.
    """
    names: dict[str, set[str]] = {}
    for record, local in state["folder_map"].items():
        names.setdefault(local, set()).add(record)
    result: dict[str, str] = {}
    for folder in getattr(library, "folders", []):
        own = folder_record_id(folder.id)
        found = names.get(folder.id, set())
        if not found or own in state["updated"]:
            found = found | {own}
        result[folder.id] = min(found)
    return result


def _local_for(library: Any, state: dict[str, Any], record_id: str) -> Any:
    local = state["folder_map"].get(record_id)
    for folder in library.folders:
        if folder.id == local or folder_record_id(folder.id) == record_id:
            return folder
    return None


def notice_folder_changes(library: Any, state: dict[str, Any], now: str) -> None:
    """What changed here since the last pass, before anybody else is read."""
    for record_id in [key for key in state["fingerprints"] if key.startswith("folder:")]:
        folder = _local_for(library, state, record_id)
        if folder is None:
            state["tombstones"].setdefault(record_id, now)
            _forget(state, record_id)
        elif state["fingerprints"][record_id] != fingerprint(_core(folder)):
            state["fingerprints"][record_id] = fingerprint(_core(folder))
            state["updated"][record_id] = now


def _forget(state: dict[str, Any], record_id: str) -> None:
    for table in ("fingerprints", "updated", "folder_map", "carried"):
        state[table].pop(record_id, None)


def _parents_first(rows: dict[str, Incoming]) -> list[Incoming]:
    ordered: list[Incoming] = []
    done: set[str] = set()
    for start in rows:
        chain: list[str] = []
        at = start
        while at in rows and at not in done:
            done.add(at)
            chain.append(at)
            at = str(rows[at].row.get("parent", "") or "")
        ordered.extend(rows[record_id] for record_id in reversed(chain))
    return ordered


def _would_loop(library: Any, folder: Any, parent: Any) -> bool:
    seen: set[str] = set()
    while parent is not None and parent.id not in seen:
        if parent.id == folder.id:
            return True
        seen.add(parent.id)
        parent = library.find_folder(parent.parent_folder_id or "")
    return False


def apply_folders(library: Any, state: dict[str, Any], incoming: IncomingRows, report: Any) -> None:
    """Folders made, renamed or moved on another device since this one knew them."""
    from quill.core.podcasts.models import PodcastFolder
    from quill.core.podcasts.subscriptions import new_id

    rows = {
        key: item
        for key, item in incoming.best.items()
        if key.startswith("folder:") and not item.deleted
    }
    for item in _parents_first(rows):
        row = item.row
        record_id = str(row["id"])
        gone = parse_instant(state["tombstones"].get(record_id))
        if gone is not None and item.instant <= gone:
            continue  # removed here since then
        state["tombstones"].pop(record_id, None)
        folder = _local_for(library, state, record_id)
        known = parse_instant(state["updated"].get(record_id))
        if folder is not None and known is not None and item.instant <= known:
            continue
        state["carried"][record_id] = {k: v for k, v in row.items() if k not in _KNOWN}
        name = str(row["name"]).strip()[:120]
        parent_record = str(row.get("parent", "") or "")
        parent = _local_for(library, state, parent_record) if parent_record else None
        if folder is None:
            under = parent.id if parent is not None else None
            folder = next(
                (
                    one
                    for one in library.folders
                    if one.name == name and (one.parent_folder_id or None) == under
                ),
                None,
            )
            if folder is None:
                folder = PodcastFolder(id=new_id(), name=name, parent_folder_id=under)
                library.folders.append(folder)
                report.changed = True
                report.said.append(f"Added the folder {name}, made on {item.device}.")
        else:
            if folder.name != name:
                report.said.append(
                    f"Renamed the folder {folder.name} to {name}, changed on {item.device}."
                )
                folder.name = name
                report.changed = True
            readable = parent is not None or not parent_record
            under = parent.id if parent is not None else None
            if (
                readable
                and (folder.parent_folder_id or None) != under
                and not _would_loop(library, folder, parent)
            ):
                folder.parent_folder_id = under
                report.changed = True
                where = f"into {parent.name}" if parent is not None else "to the top level"
                report.said.append(f"Moved the folder {name} {where}, changed on {item.device}.")
        state["folder_map"][record_id] = folder.id
        state["updated"][record_id] = str(row["updated_at"])
        state["fingerprints"][record_id] = fingerprint(_core(folder))


def apply_folder_removals(
    library: Any, state: dict[str, Any], incoming: IncomingRows, report: Any
) -> None:
    """Folders removed elsewhere. Run after the podcasts have been filed."""
    for record_id, item in incoming.best.items():
        if not record_id.startswith("folder:") or not item.deleted:
            continue
        folder = _local_for(library, state, record_id)
        known = parse_instant(state["updated"].get(record_id))
        if folder is None or (known is not None and item.instant < known):
            continue
        if incoming.doubts(record_id, item.instant):
            continue
        records = {r for r, local in state["folder_map"].items() if local == folder.id}
        library.delete_folder(folder.id, contents="promote")
        report.changed = True
        report.said.append(
            f"Removed the folder {folder.name}, removed on {item.device}. "
            "The podcasts in it are still followed."
        )
        for one in records | {record_id}:
            _forget(state, one)
            state["tombstones"][one] = str(item.row["updated_at"])


def folder_rows(library: Any, state: dict[str, Any], now: str) -> list[dict[str, Any]]:
    """This device's folders, as it shares them."""
    rows: list[dict[str, Any]] = []
    names = record_names(library, state)
    for folder in getattr(library, "folders", []):
        record_id = names[folder.id]
        mark = fingerprint(_core(folder))
        if state["fingerprints"].get(record_id) != mark:
            state["fingerprints"][record_id] = mark
            state["updated"][record_id] = now
        row: dict[str, Any] = dict(state["carried"].get(record_id, {}))
        row.update({
            "id": record_id,
            "kind": "folder",
            "name": folder.name,
            "updated_at": state["updated"][record_id],
        })
        if folder.parent_folder_id in names:
            row["parent"] = names[folder.parent_folder_id]
        rows.append(row)
    return rows
