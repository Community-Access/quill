"""The local side of reviewed portable Radio sync.

One category is applied at a time, atomically in the category's existing
store. No cross-file overwrite or automatic playback is involved. If writing
the shared folder fails after the approved local write, the next preview
reconciles it; never announce full sync success in that case.
"""

from __future__ import annotations

import hashlib
import secrets
import socket
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

from quill.core.file_lock import serialized_write
from quill.core.radio.favorites import RadioFavoritesStore, save_favorites
from quill.core.radio.favorites_serialization import _parse_favorites, _payload
from quill.core.radio.receiver_presets import StoredReceiverPreset, presets_path
from quill.core.radio.saved_receivers import (
    SavedReceiver,
    load_saved_receivers,
    save_saved_receivers,
)
from quill.core.storage import read_json_strict, write_json_atomic
from quill.core.sync.radio_library_merge import Plan, preview, publish, read_devices
from quill.core.sync.radio_library_records import (
    LibraryRow,
    apply_favorites,
    collect_favorites,
    collect_presets,
    enroll_favorites,
    preset_row,
)

_ID_FILE = "radio_library_device.json"


def _machine() -> str:
    return hashlib.sha256(socket.gethostname().encode()).hexdigest()


def device_identity(data_dir: Path) -> str:
    """Read local identity, or propose a new one without writing before approval."""
    saved = read_json_strict(data_dir / _ID_FILE, {}, expected_type=dict)
    identity = saved.get("id")
    if (
        saved.get("machine") == _machine()
        and isinstance(identity, str)
        and len(identity) == 16
        and all(c in "0123456789abcdef" for c in identity)
    ):
        return identity
    return secrets.token_hex(8)


def claim_device_identity(data_dir: Path, device: str) -> None:
    target = data_dir / _ID_FILE
    with serialized_write(target):
        current = read_json_strict(target, {}, expected_type=dict)
        if current.get("machine") == _machine() and current.get("id") not in (None, device):
            raise ValueError("This device identity changed. Review again before syncing.")
        write_json_atomic(target, {"id": device, "machine": _machine()})


def _preset_rows(data_dir: Path) -> tuple[list[dict[str, Any]], tuple[StoredReceiverPreset, ...]]:
    raw = read_json_strict(presets_path(data_dir), [], expected_type=list)
    parsed: list[StoredReceiverPreset] = []
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("Receiver presets could not be read safely.")
        try:
            if not isinstance(item["receiver_identity"], str) or not isinstance(item["name"], str):
                raise ValueError
            frequency = Decimal(str(item["frequency_mhz"]))
            if not frequency.is_finite():
                raise ValueError
            parsed.append(
                StoredReceiverPreset(
                    item["receiver_identity"],
                    item["name"],
                    frequency,
                    str(item.get("mode") or "FM"),
                    item.get("filter_hz"),
                )
            )
        except (ArithmeticError, TypeError, KeyError, ValueError) as error:
            raise ValueError("Receiver presets could not be read safely.") from error
    return raw, tuple(parsed)


def _raw_preserved(raw: object, normalized: object) -> bool:
    """A sync rewrite must not drop fields or silently normalize private rows."""
    if isinstance(raw, dict):
        return isinstance(normalized, dict) and all(
            key in normalized and _raw_preserved(value, normalized[key])
            for key, value in raw.items()
        )
    if isinstance(raw, list):
        return (
            isinstance(normalized, list)
            and len(raw) == len(normalized)
            and all(
                _raw_preserved(left, right) for left, right in zip(raw, normalized, strict=True)
            )
        )
    return raw == normalized


def _favorites_snapshot(data_dir: Path) -> tuple[dict[str, Any], RadioFavoritesStore]:
    """Do not treat skipped malformed/future records as deleted or overwrite them."""
    raw = read_json_strict(
        data_dir / "radio_favorites.json",
        {"favorites": []},
        expected_type=dict,
    )
    store = _parse_favorites(raw)
    entries = raw.get("favorites")
    if (
        store.read_failed
        or not isinstance(entries, list)
        or len(entries) != len(store.favorites)
        or not _raw_preserved(raw, _payload(store))
    ):
        raise ValueError("Favorites could not be read safely.")
    return raw, store


@dataclass(slots=True)
class LocalReview:
    category: str
    folder: Path
    device: str
    snapshot: Any
    plan: Plan
    folder_identity: tuple[int, int]


def _folder_identity(folder: Path) -> tuple[int, int]:
    if folder.resolve(strict=True) != folder or not folder.is_dir():
        raise ValueError("The chosen sharing folder was replaced. Choose it again.")
    info = folder.stat()
    return info.st_dev, info.st_ino


def _check_folder(review: LocalReview) -> None:
    if _folder_identity(review.folder) != review.folder_identity:
        raise ValueError("The chosen sharing folder was replaced. Choose it again.")


def prepare(data_dir: Path, folder: Path, category: str) -> LocalReview:
    if category not in (
        "stations",
        "playlists",
        "guarded_stations",
        "receivers",
        "receiver_entries",
    ):
        raise ValueError("Choose one library category.")
    resolved = folder.resolve(strict=True)
    local = data_dir.resolve()
    if resolved == local or local in resolved.parents or resolved in local.parents:
        raise ValueError("Choose a separate shared folder, not the QUILL data folder.")
    if not resolved.is_dir():
        raise ValueError("Choose an existing shared directory.")
    snapshot: Any
    if category == "receiver_entries":
        snapshot = load_saved_receivers(data_dir)
        records = _collect_entries(snapshot)
    elif category == "receivers":
        snapshot, presets = _preset_rows(data_dir)
        records = collect_presets(presets)
    else:
        snapshot, favorites = _favorites_snapshot(data_dir)
        records = collect_favorites(favorites)
    device = device_identity(data_dir)
    plan = preview(records, read_devices(resolved), device, frozenset({category}))
    return LocalReview(category, resolved, device, snapshot, plan, _folder_identity(resolved))


def _collect_entries(entries: tuple[SavedReceiver, ...]) -> dict[str, LibraryRow]:
    rows: dict[str, LibraryRow] = {}
    for entry in entries:
        record = LibraryRow.from_dict({
            "category": "receiver_entries",
            "address": entry.address,
            "name": entry.name,
            "receiver_kind": entry.receiver_type.value,
        })
        if record is None or record.key in rows:
            raise ValueError("Saved receiver identities cannot be synced safely.")
        rows[record.key] = record
    return rows


def _apply_entries(
    entries: tuple[SavedReceiver, ...], changes: dict[str, LibraryRow | None]
) -> tuple[SavedReceiver, ...]:
    existing = _collect_entries(entries)
    for key, row in changes.items():
        if row is None:
            existing.pop(key, None)
        else:
            existing[key] = row
    result = []
    for row in existing.values():
        parsed = SavedReceiver.from_dict({
            "address": row.address,
            "name": row.name,
            "receiver_type": row.receiver_kind,
        })
        if parsed is None:
            raise ValueError("A shared receiver identity cannot be saved safely.")
        result.append(parsed)
    return tuple(result)


def _apply_receivers(
    raw: list[dict[str, Any]],
    parsed: tuple[StoredReceiverPreset, ...],
    rows: dict[str, LibraryRow | None],
) -> list[dict[str, Any]]:
    result = []
    seen: set[str] = set()
    for item, preset in zip(raw, parsed, strict=True):
        row = preset_row(preset)
        if row is None or row.key not in rows:
            result.append(item)
            continue
        seen.add(row.key)
        newer = rows[row.key]
        if newer is not None:
            result.append({**item, **_preset_payload(newer)})
    result.extend(
        _preset_payload(row) for key, row in rows.items() if key not in seen and row is not None
    )
    return result


def _preset_payload(row: LibraryRow) -> dict[str, object]:
    return {
        "receiver_identity": row.address,
        "name": row.name,
        "frequency_mhz": row.frequency,
        "mode": row.mode,
        "filter_hz": row.filter_hz,
    }


def apply_local(
    data_dir: Path,
    review: LocalReview,
    *,
    live_favorites: RadioFavoritesStore | None = None,
    check_remote: bool = True,
) -> RadioFavoritesStore | None:
    """Apply only exact approved preview; local revision and remote checked again.

    Caller must prevent another app from overwriting the open favorites store.
    Receiver presets have no live library, but the same exact-read check applies.
    """
    _check_folder(review)
    if check_remote and read_devices(review.folder) != review.plan.previous:
        raise ValueError("The shared folder changed. Review again before syncing.")
    claim_device_identity(data_dir, review.device)
    changes = review.plan.local_changes()
    if review.category == "receiver_entries":
        entries = load_saved_receivers(data_dir)
        if entries != review.snapshot:
            raise ValueError("Saved receiver identities changed. Review again.")
        if changes:
            save_saved_receivers(data_dir, _apply_entries(entries, changes), expected=entries)
        updated = None
    elif review.category == "receivers":
        raw, parsed = _preset_rows(data_dir)
        if raw != review.snapshot:
            raise ValueError("Receiver presets changed. Review again before syncing.")
        if changes:
            write_json_atomic(presets_path(data_dir), _apply_receivers(raw, parsed, changes))
        updated = None
    else:
        favorite_raw, updated = _favorites_snapshot(data_dir)
        if favorite_raw != review.snapshot or (
            live_favorites is not None
            and (live_favorites.read_failed or _payload(live_favorites) != _payload(updated))
        ):
            raise ValueError("Favorites changed. Close other editing windows and review again.")
        if changes:
            # Enroll stable identities even when the first pass has no incoming edits.
            # Apply all rows in the selected category for order and pin parity.
            rows = {
                key: record.row
                for key, record in review.plan.records.items()
                if key.startswith(review.category + ":")
            }
            apply_favorites(updated, rows)
        if review.category == "stations":
            enroll_favorites(updated)
        if _payload(updated) != _payload(_parse_favorites(favorite_raw)):
            save_favorites(data_dir, updated)
    return updated


def finish(review: LocalReview) -> None:
    _check_folder(review)
    publish(review.folder, review.device, review.plan)
