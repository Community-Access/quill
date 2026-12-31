"""Apply a listener-reviewed public replacement without replacing the favorite."""

from __future__ import annotations

from dataclasses import replace

from quill.core.public_collection import portable_address as public_station_address
from quill.core.radio.favorites import RadioFavoritesStore, is_place
from quill.core.radio.models import RadioStation, is_retired_somafm_station


def repaired_station(old: RadioStation, replacement: str) -> RadioStation | None:
    """Preserve a portable old identity for existing views, order and shortcuts.

    If the old address includes a secret, it must not become a persisted ID.
    A directory ID is safe to keep; a URL-keyed private/expired favorite
    cannot yet be migrated without changing shortcuts, so leave it untouched.
    """
    url = public_station_address(replacement)
    if (
        not url
        or old.is_recording
        or is_place(old)
        or is_retired_somafm_station(stream_url=url, homepage=old.homepage, source=old.source)
    ):
        return None
    identity = old.station_uuid or public_station_address(old.stream_url)
    if not identity:
        return None
    return replace(old, stream_url=url, station_uuid=identity)


def apply_repair(store: RadioFavoritesStore, key: str, expected_url: str, replacement: str) -> bool:
    """Refuse stale UI results, duplicates and an unreadable favorites store."""
    if store.read_failed:
        return False
    favorite = store.find(key)
    if favorite is None or favorite.station.stream_url != expected_url:
        return False
    healed = repaired_station(favorite.station, replacement)
    if healed is None or any(
        row is not favorite and row.station.stream_url == healed.stream_url
        for row in store.favorites
    ):
        return False
    favorite.station = healed
    return True
