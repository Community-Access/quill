"""Keep discovery listings across Radio sessions, not receiver connections."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit

from quill.core.radio.receivers import (
    ReceiverAccess,
    ReceiverCache,
    ReceiverType,
    RemoteReceiver,
    normalize_receivers,
    public_https_address,
    receiver_identity,
)
from quill.core.storage import StoreUnreadableError, read_json_strict, write_json_atomic

_MAX_LISTINGS = 4096
_FIELDS = {"name": 180, "location": 180, "country": 180, "source": 100}


def _origin(value: object) -> str:
    if not isinstance(value, str) or len(value) > 512:
        return ""
    address = public_https_address(value)
    if not address or any(ord(char) < 33 or char in "\\" for char in address):
        return ""
    try:
        parts = urlsplit(address)
        # Persist only public HTTPS origins: credentials or tokens can live in
        # user info, paths, queries or fragments. Never persist those portions.
        if parts.username is not None or parts.path or parts.query or parts.fragment:
            return ""
        _ = parts.port
    except ValueError:
        return ""
    return address


def _row(item: RemoteReceiver) -> dict[str, str] | None:
    address = _origin(item.address)
    if item.bridge_initial is not None or not address or not item.name:
        return None
    return {
        "address": address,
        "type": item.receiver_type.value,
        "access": _restricted_access(item.access).value,
        **{field: getattr(item, field)[:limit] for field, limit in _FIELDS.items()},
    }


def _restricted_access(value: object) -> ReceiverAccess:
    if value == ReceiverAccess.DENIED:
        return ReceiverAccess.DENIED
    if value == ReceiverAccess.LISTEN_ONLY:
        return ReceiverAccess.LISTEN_ONLY
    return ReceiverAccess.UNKNOWN


def _receiver(value: object) -> RemoteReceiver | None:
    if not isinstance(value, dict):
        return None
    address = _origin(value.get("address"))
    if not address:
        return None
    labels = {}
    for field, limit in _FIELDS.items():
        label = value.get(field)
        if not isinstance(label, str) or len(label) > limit or (label and not label.isprintable()):
            return None
        labels[field] = label
    kind_name = value.get("type")
    if not isinstance(kind_name, str):
        return None
    try:
        kind = ReceiverType(kind_name)
    except (TypeError, ValueError):
        return None
    if not labels["name"].strip():
        return None
    return RemoteReceiver(
        identity=receiver_identity(address),
        address=address,
        website=address,
        receiver_type=kind,
        # A saved listing is not evidence of the operator's current permission.
        access=_restricted_access(value.get("access")),
        name=labels["name"],
        location=labels["location"],
        country=labels["country"],
        source=labels["source"],
    )


def load_receiver_directory(data_dir: Path) -> ReceiverCache:
    try:
        raw = read_json_strict(data_dir / "radio_receiver_directory.json", {}, expected_type=dict)
    except StoreUnreadableError:
        return ReceiverCache()
    rows = raw.get("receivers")
    if raw.get("version") != 1 or not isinstance(rows, list):
        return ReceiverCache()
    stamp = raw.get("fetched_at")
    try:
        parsed = datetime.fromisoformat(stamp) if isinstance(stamp, str) else None
        fetched_at = parsed.astimezone(UTC) if parsed is not None and parsed.tzinfo else None
    except (ValueError, OverflowError):
        fetched_at = None
    receivers = normalize_receivers(
        item for row in rows[:_MAX_LISTINGS] if (item := _receiver(row)) is not None
    )
    return ReceiverCache(receivers=receivers, fetched_at=fetched_at)


def save_receiver_directory(data_dir: Path, cache: ReceiverCache) -> None:
    rows = [row for item in cache.receivers if (row := _row(item)) is not None]
    # This is rebuildable discovery data, not settings. Empty results don't
    # erase an earlier useful snapshot.
    if rows:
        write_json_atomic(
            data_dir / "radio_receiver_directory.json",
            {
                "version": 1,
                "receivers": rows[:_MAX_LISTINGS],
                "fetched_at": cache.fetched_at.isoformat() if cache.fetched_at else None,
            },
        )


def retain_known_receivers(current: ReceiverCache, fresh: ReceiverCache) -> ReceiverCache:
    """Prefer current provider replies without wiping the list on a failed refresh."""
    if not fresh.receivers:
        return replace(current, failed_sources=fresh.failed_sources)
    return replace(
        fresh,
        receivers=normalize_receivers((*fresh.receivers, *current.receivers))[:_MAX_LISTINGS],
    )
