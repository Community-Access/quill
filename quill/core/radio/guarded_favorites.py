"""Saved playlist children are opaque places, never ordinary stream records.

Older clients see a blank stream and an unsupported browse place; they cannot
turn a saved public-only address into an unguarded native or scheduled stream.
"""

from __future__ import annotations

from quill.core.public_collection import portable_address
from quill.core.radio.address_kind import is_subscriber_only_url
from quill.core.radio.browse_nodes import make_id, split_id
from quill.core.radio.favorites import RadioFavoritesStore, place_node_id, place_station
from quill.core.radio.models import RadioStation, is_retired_somafm_station

KIND = "guardedplayliststation"


def addresses(station: object) -> tuple[str, str] | None:
    kind, args = split_id(place_node_id(station))
    if kind != KIND or len(args) != 2 or getattr(station, "stream_url", False):
        return None
    source, address = (portable_address(item) for item in args)
    if (
        not source
        or not address
        or is_subscriber_only_url(source)
        or is_subscriber_only_url(address)
        or is_retired_somafm_station(stream_url=address)
    ):
        return None
    return source, address


def from_row(row: RadioStation) -> RadioStation | None:
    source = portable_address(row.playlist_source_url)
    address = portable_address(row.stream_url)
    if (
        not source
        or not address
        or is_subscriber_only_url(source)
        or is_subscriber_only_url(address)
        or is_retired_somafm_station(stream_url=address, homepage=row.homepage, source=row.source)
    ):
        return None
    return place_station(
        make_id(KIND, source, address), row.name, source="Guarded playlist favorite"
    )


def playable(station: RadioStation, *, label: str) -> RadioStation | None:
    pair = addresses(station)
    if pair is None:
        return None
    source, address = pair
    return RadioStation(label, address, source="Followed playlist", playlist_source_url=source)


def already_saved(store: RadioFavoritesStore, row: RadioStation) -> bool:
    """Do not change a pre-existing favorite, even with a different publisher ID."""
    return any(
        favorite.station.stream_url == row.stream_url
        or ((pair := addresses(favorite.station)) is not None and pair[1] == row.stream_url)
        for favorite in store.favorites
    )


def save(store: RadioFavoritesStore, row: RadioStation, *, folder: str = "") -> bool:
    place = from_row(row)
    return bool(
        place
        and not store.read_failed
        and not already_saved(store, row)
        and store.add(place, folder=folder, custom=True)
    )
