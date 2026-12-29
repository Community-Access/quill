"""Explicit public-only records for the portable Radio library.

No session permissions, stream credentials, listening history or playback
preferences cross this boundary. Unknown and unshareable local rows remain local.
"""

from __future__ import annotations

import hashlib
import ipaddress
import re
from dataclasses import dataclass, replace
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

from quill.core.arrange import ListState, ordered
from quill.core.arrange_presentation import NamedView, ViewCollection
from quill.core.radio import guarded_favorites
from quill.core.radio.address_kind import is_subscriber_only_url
from quill.core.radio.browse_nodes import make_id, split_id
from quill.core.radio.favorites import (
    FavoriteStation,
    RadioFavoritesStore,
    place_node_id,
    place_station,
)
from quill.core.radio.models import RadioStation, is_retired_somafm_station
from quill.core.radio.public_audio_session import is_followed_row, is_guarded_session
from quill.core.radio.receiver_presets import StoredReceiverPreset
from quill.core.sync import guarded_membership_records

_CATEGORIES = frozenset({
    "stations",
    "playlists",
    "guarded_stations",
    "receivers",
    "receiver_entries",
    "cast_collections",
    guarded_membership_records.CATEGORY,
})
_PRIVATE_SUFFIXES = (
    ".local",
    ".localhost",
    ".internal",
    ".home",
    ".lan",
    ".test",
    ".invalid",
    ".onion",
)
_SENSITIVE_PATH = re.compile(r"(?:^|/)(?:token|auth|password|secret|key|private)(?:/|$)", re.I)


def public_url(raw: object, *, receiver: bool = False) -> str:
    """Conservative syntax-only portability check; never contact the host.

    A public-looking URL isn't proof of authorization. The review names the
    exact addresses before they are written; ambiguous query URLs stay local.
    """
    if not isinstance(raw, str) or not raw or len(raw) > 1024:
        return ""
    if any(ord(c) <= 32 or ord(c) >= 127 or c in "\\" for c in raw):
        return ""
    try:
        parts = urlsplit(raw)
        host = (parts.hostname or "").casefold().rstrip(".")
        if (
            parts.scheme not in (("https",) if receiver else ("http", "https"))
            or not host
            or parts.username is not None
            or parts.password is not None
            or parts.query
            or parts.fragment
            or "?" in raw
            or "#" in raw
            or _SENSITIVE_PATH.search(parts.path)
            or "%" in parts.path
            or (receiver and parts.path not in ("", "/"))
        ):
            return ""
        _ = parts.port
        try:
            address = ipaddress.ip_address(host)
        except ValueError:
            if (
                "." not in host
                or host.endswith(_PRIVATE_SUFFIXES)
                or not re.fullmatch(r"[a-z0-9.-]+", host)
                or not re.search(r"[a-z]", host.rsplit(".", 1)[-1])
            ):
                return ""
        else:
            if not address.is_global or address.is_multicast:
                return ""
    except (ValueError, UnicodeError):
        return ""
    if is_subscriber_only_url(raw) or is_retired_somafm_station(stream_url=raw):
        return ""
    if host == "iheart.com" or host.endswith((".iheart.com", ".ihrhls.com")):
        return ""
    return raw.rstrip("/").casefold() if receiver else raw


def _text(value: object, limit: int = 240) -> str:
    return (
        value
        if isinstance(value, str) and len(value) <= limit and (not value or value.isprintable())
        else ""
    )


def _key(category: str, identity: str) -> str:
    return f"{category}:" + hashlib.sha256(identity.encode()).hexdigest()


@dataclass(frozen=True, slots=True)
class LibraryRow:
    category: str
    address: str
    name: str
    alias: str = ""
    folder: str = ""
    order: int = 0
    pinned: bool = False
    frequency: str = ""
    mode: str = ""
    filter_hz: int | None = None
    source_url: str = ""
    pin_order: int = 0
    folder_marker: bool = False
    portable_id: str = ""
    directory_uuid: str = ""
    receiver_kind: str = ""
    publisher: str = ""
    title: str = ""

    @property
    def key(self) -> str:
        identity = "folder\0" + self.name if self.folder_marker else self.address
        if self.category == "stations" and not self.folder_marker:
            identity = self.portable_id
        if self.category in {"guarded_stations", guarded_membership_records.CATEGORY}:
            identity = self.source_url + "\0" + self.address
        if self.category == "receivers":
            identity += "\0" + self.name
        return _key(self.category, identity)

    def to_dict(self) -> dict[str, object]:
        if self.category == guarded_membership_records.CATEGORY:
            return guarded_membership_records.pack(self)
        if self.folder_marker:
            return {"category": "stations", "name": self.name, "folder_marker": True}
        if self.category == "receiver_entries":
            return {
                "category": self.category,
                "address": self.address,
                "name": self.name,
                "receiver_kind": self.receiver_kind,
            }
        if self.category == "receivers":
            return {
                "category": self.category,
                "address": self.address,
                "name": self.name,
                "frequency": self.frequency,
                "mode": self.mode,
                "filter_hz": self.filter_hz,
            }
        return {
            "category": self.category,
            "address": self.address,
            "name": self.name,
            "alias": self.alias,
            "folder": self.folder,
            "order": self.order,
            "pinned": self.pinned,
            "source_url": self.source_url,
            "pin_order": self.pin_order,
            "portable_id": self.portable_id,
            "directory_uuid": self.directory_uuid,
            "publisher": self.publisher,
            "title": self.title,
        }

    @classmethod
    def from_dict(cls, raw: object) -> LibraryRow | None:
        if not isinstance(raw, dict) or raw.get("category") not in _CATEGORIES:
            return None
        category = str(raw["category"])
        if category == guarded_membership_records.CATEGORY:
            return guarded_membership_records.parse(raw)
        if raw.get("folder_marker") is True:
            name = _text(raw.get("name"))
            if category != "stations" or not name or name != name.strip("/"):
                return None
            if any(part in {"", ".", ".."} for part in name.split("/")):
                return None
            return cls(category, "", name, folder_marker=True)
        address = public_url(
            raw.get("address"), receiver=category in {"receivers", "receiver_entries"}
        )
        name = _text(raw.get("name"))
        if not address or not name:
            return None
        if category == "receiver_entries":
            from quill.core.radio.receivers import ReceiverType

            kind_name = raw.get("receiver_kind")
            if not isinstance(kind_name, str):
                return None
            try:
                kind = ReceiverType(kind_name)
            except (TypeError, ValueError):
                return None
            return cls(category, address, name, receiver_kind=kind.value)
        if category == "receivers":
            frequency = _text(raw.get("frequency"), 30)
            mode = _text(raw.get("mode"), 20)
            filter_hz = raw.get("filter_hz")
            try:
                number = Decimal(frequency)
                if not number.is_finite() or not 0 < number <= 10_000 or not mode:
                    return None
            except InvalidOperation:
                return None
            if filter_hz is not None and (
                type(filter_hz) is not int or not 0 < filter_hz <= 1_000_000
            ):
                return None
            return cls(category, address, name, frequency=frequency, mode=mode, filter_hz=filter_hz)
        order = raw.get("order")
        pinned = raw.get("pinned")
        if type(order) is not int or not 0 <= order < 20_000 or type(pinned) is not bool:
            return None
        alias, folder = _text(raw.get("alias")), _text(raw.get("folder"))
        if alias != raw.get("alias") or folder != raw.get("folder"):
            return None
        source = raw.get("source_url", "")
        if category == "guarded_stations":
            if not raw.keys() <= {
                "category",
                "address",
                "name",
                "alias",
                "folder",
                "order",
                "pinned",
                "source_url",
                "pin_order",
                "portable_id",
                "directory_uuid",
                "publisher",
                "title",
            }:
                return None
            if (
                not isinstance(source, str)
                or not public_url(source)
                or guarded_favorites.from_row(
                    RadioStation(name, address, playlist_source_url=source)
                )
                is None
            ):
                return None
        elif source != "":
            return None  # no provenance may be silently downgraded to an ordinary stream
        portable_id, directory_uuid = raw.get("portable_id", ""), raw.get("directory_uuid", "")
        if category == "stations":
            if not isinstance(portable_id, str) or not re.fullmatch(r"[a-f0-9]{64}", portable_id):
                return None
            if directory_uuid and (
                not isinstance(directory_uuid, str)
                or not _DIRECTORY_UUID.fullmatch(directory_uuid)
                or portable_id != _stable_id(directory_uuid, "")
            ):
                return None
        elif portable_id or directory_uuid:
            return None
        publisher, title = _text(raw.get("publisher", ""), 200), _text(raw.get("title", ""), 200)
        if category == "cast_collections":
            if any(len(text) > 200 for text in (name, alias, folder)) or order >= 256:
                return None
            if publisher != raw.get("publisher", "") or title != raw.get("title", ""):
                return None
            if any("@" in text or "://" in text for text in (publisher, title)):
                return None
        elif publisher or title:
            return None
        pin_order = raw.get("pin_order", order if pinned else 0)
        if type(pin_order) is not int or not 0 <= pin_order < 20_000:
            return None
        if category == "cast_collections" and pin_order > 256:
            return None
        return cls(
            category,
            address,
            name,
            alias,
            folder,
            order,
            pinned,
            source_url=public_url(source),
            pin_order=pin_order,
            portable_id=portable_id,
            directory_uuid=directory_uuid,
            publisher=publisher,
            title=title,
        )


_DIRECTORY_UUID = re.compile(r"[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}")


def _stable_id(uuid: str, url: str) -> str:
    return hashlib.sha256(("uuid\0" + uuid if uuid else "url\0" + url).encode()).hexdigest()


def favorite_row(favorite: FavoriteStation, order: int, pinned: bool) -> LibraryRow | None:
    station = favorite.station
    node = place_node_id(station)
    category = "stations"
    source_url = ""
    if node:
        kind, args = split_id(node)
        pair = guarded_favorites.addresses(station)
        if pair is not None and node == make_id(guarded_favorites.KIND, *pair):
            source_url, address = pair
            category = "guarded_stations"
        elif kind == "followedplaylist" and len(args) == 1 and not station.stream_url:
            address = args[0]
            category = "playlists"
        else:
            return None
    else:
        if (
            station.is_recording
            or is_followed_row(station)
            or is_guarded_session(station)
            or station.source.casefold() == "iheart"
            or is_retired_somafm_station(source=station.source)
        ):
            return None
        address = station.stream_url
    portable_id = directory_uuid = ""
    if category == "stations":
        directory_uuid = (
            station.station_uuid.lower()
            if _DIRECTORY_UUID.fullmatch(station.station_uuid.lower())
            else ""
        )
        portable_id = favorite.portable_id or _stable_id(
            directory_uuid or station.station_uuid, address
        )
        if directory_uuid and _stable_id(directory_uuid, "") != portable_id:
            directory_uuid = ""
    return LibraryRow.from_dict({
        "category": category,
        "address": address,
        "name": station.name,
        "alias": favorite.custom_name,
        "folder": favorite.folder,
        "order": order,
        "pinned": pinned,
        "source_url": source_url,
        "portable_id": portable_id,
        "directory_uuid": directory_uuid,
    })


def collect_favorites(store: RadioFavoritesStore) -> dict[str, LibraryRow]:
    if store.read_failed:
        raise ValueError("Favorites could not be read; nothing will be synced.")
    result: dict[str, LibraryRow] = {}
    presentation = store.presentation.rows
    orders: dict[str, int] = {}
    by_key = {favorite.key: favorite for favorite in store.favorites}
    if len(by_key) != len(store.favorites):
        raise ValueError("Duplicate local favorite identities need review before syncing.")
    for key in ordered(by_key, presentation.order):
        favorite = by_key[key]
        row = favorite_row(favorite, 0, favorite.key in presentation.pinned)
        if row is not None:
            order = orders.get(row.category, 0)
            orders[row.category] = order + 1
            row = replace(row, order=order)
            if row.key in result:
                raise ValueError("Duplicate public favorites need review before syncing.")
            result[row.key] = row
    for folder in store.folders:
        marker = LibraryRow.from_dict({
            "category": "stations",
            "folder_marker": True,
            "name": folder,
        })
        if marker is not None:
            result[marker.key] = marker
    # Only public pins in each category count toward the portable pin order.
    by_local = {
        f.key: row for f in store.favorites if (row := favorite_row(f, 0, True)) is not None
    }
    pin_orders: dict[str, int] = {}
    for key in presentation.pinned:
        candidate = by_local.get(key)
        if candidate is not None and candidate.key in result:
            pin_order = pin_orders.get(candidate.category, 0)
            pin_orders[candidate.category] = pin_order + 1
            result[candidate.key] = replace(result[candidate.key], pin_order=pin_order)
    return result


def preset_row(preset: StoredReceiverPreset) -> LibraryRow | None:
    return LibraryRow.from_dict({
        "category": "receivers",
        "address": preset.receiver_identity,
        "name": preset.name,
        "frequency": str(preset.frequency_mhz),
        "mode": preset.mode,
        "filter_hz": preset.filter_hz,
    })


def collect_presets(presets: tuple[StoredReceiverPreset, ...]) -> dict[str, LibraryRow]:
    result: dict[str, LibraryRow] = {}
    for preset in presets:
        row = preset_row(preset)
        if row is not None:
            if row.key in result:
                raise ValueError("Duplicate receiver presets need review before syncing.")
            result[row.key] = row
    return result


def enroll_favorites(store: RadioFavoritesStore) -> None:
    """Pin a portable identity at first approval without changing local order."""
    for favorite in store.favorites:
        row = favorite_row(favorite, 0, False)
        if row is not None and row.category == "stations":
            favorite.portable_id = row.portable_id


def _replace_slots(
    old: tuple[str, ...], selected: set[str], new: tuple[str, ...]
) -> tuple[str, ...]:
    """Only replace selected slots; unrelated local rows never slide arbitrarily."""
    remaining = iter(new)
    result = []
    for key in old:
        if key in selected:
            chosen = next(remaining, None)
            if chosen is not None:
                result.append(chosen)
        else:
            result.append(key)
    return tuple(dict.fromkeys((*result, *remaining)))


def _remap_view(view: NamedView, changes: dict[str, str]) -> NamedView:
    def keys(items: tuple[str, ...]) -> tuple[str, ...]:
        return tuple(dict.fromkeys(changes.get(key, key) for key in items if changes.get(key, key)))

    p = view.presentation
    return replace(
        view,
        presentation=replace(
            p, rows=ListState(keys(p.rows.order), keys(p.rows.pinned)), hidden=keys(p.hidden)
        ),
        names=tuple((changes.get(k, k), v) for k, v in view.names if changes.get(k, k)),
    )


def _remap_views(views: ViewCollection, changes: dict[str, str]) -> ViewCollection:
    return ViewCollection(
        _remap_view(views.active, changes),
        tuple((name, _remap_view(view, changes)) for name, view in views.saved),
    )


def apply_favorites(store: RadioFavoritesStore, rows: dict[str, LibraryRow | None]) -> None:
    """Change public records only, preserving local station metadata and options.

    A directory identity (or enrolled custom identity) is separate from the
    changing stream URL. A repaired link never deletes the existing favorite.
    """
    present: dict[str, FavoriteStation] = {}
    original_pins = store.presentation.rows.pinned
    original_order = tuple(
        dict.fromkeys((*store.presentation.rows.order, *(f.key for f in store.favorites)))
    )
    for index, existing in enumerate(store.favorites):
        row = favorite_row(existing, index, existing.key in original_pins)
        if row is not None:
            present[row.key] = existing
    selected = {favorite.key for key, favorite in present.items() if key in rows}
    original_by_key = {f.key: f for f in store.favorites}
    if len(original_by_key) != len(store.favorites):
        raise ValueError("Duplicate local favorite identities need review before syncing.")
    changes: dict[str, str] = {}
    local_folders = {
        marker.key: folder
        for folder in store.folders
        if (
            marker := LibraryRow.from_dict({
                "category": "stations",
                "folder_marker": True,
                "name": folder,
            })
        )
        is not None
    }
    for key, row in rows.items():
        if row is not None and row.folder_marker:
            if row.name not in store.folders:
                store.folders.append(row.name)
            continue
        if row is None and key in local_folders:
            store.folders.remove(local_folders[key])
            continue
        favorite: FavoriteStation | None = present.get(key)
        if row is None:
            if favorite is not None:
                store.favorites.remove(favorite)
                changes[favorite.key] = ""
            continue
        if row.category == "receivers":
            continue
        if favorite is None:
            if row.category == "guarded_stations":
                station = guarded_favorites.from_row(
                    RadioStation(row.name, row.address, playlist_source_url=row.source_url)
                )
                if station is None:
                    raise ValueError("A saved playlist station has an invalid public address.")
            elif row.category == "playlists":
                station = place_station(make_id("followedplaylist", row.address), row.name)
            elif row.category == "stations":
                station = RadioStation(row.name, row.address, station_uuid=row.directory_uuid)
            else:
                raise ValueError("Unexpected library category.")
            if station.station_uuid or station.stream_url:
                lookup_key = station.station_uuid or station.stream_url
                if lookup_key in original_by_key:
                    raise ValueError(
                        "A public station matches another local favorite. Review before syncing."
                    )
            favorite = FavoriteStation(station=station, custom=True, portable_id=row.portable_id)
            store.favorites.append(favorite)
            present[key] = favorite
        else:
            old_key = favorite.key
            if row.category == "stations":
                favorite.station = replace(
                    favorite.station,
                    name=row.name,
                    stream_url=row.address,
                    station_uuid=favorite.station.station_uuid or row.directory_uuid,
                )
                favorite.portable_id = row.portable_id
            else:
                favorite.station = replace(favorite.station, name=row.name)
            if favorite.key != old_key:
                if (
                    favorite.key in original_by_key
                    and original_by_key[favorite.key] is not favorite
                ):
                    raise ValueError(
                        "The repaired station matches another local favorite. "
                        "Review before syncing."
                    )
                changes[old_key] = favorite.key
        favorite.folder, favorite.custom_name = row.folder, row.alias
    ordered = sorted(
        (row.order, key, present[key])
        for key, row in rows.items()
        if row is not None and key in present
    )
    eligible = {id(f) for _, _, f in ordered}
    iterator = iter(f for _, _, f in ordered)
    store.favorites[:] = [next(iterator) if id(f) in eligible else f for f in store.favorites]
    if len({f.key for f in store.favorites}) != len(store.favorites):
        raise ValueError("Two shared records would create duplicate favorite identities.")
    store.views = _remap_views(store.views, changes)
    ordered_pins = tuple(
        f.key
        for _, _, f in sorted(
            (row.pin_order, key, present[key])
            for key, row in rows.items()
            if row is not None and row.pinned and key in present
        )
    )
    arranged = tuple(f.key for _, _, f in ordered)
    selected |= set(arranged)
    store.presentation = replace(
        store.presentation,
        rows=ListState(
            _replace_slots(original_order, selected, arranged),
            _replace_slots(original_pins, selected, ordered_pins),
        ),
    )
