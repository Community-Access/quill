"""Public, explicitly followed station lists (not HLS segment manifests).

The favorite itself is a saved browse place; only the last completely valid
snapshot is cached locally. Opening it refreshes once, not continuously.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from quill.core import http_client, net_public
from quill.core.error_codes import CodedError
from quill.core.file_lock import serialized_write
from quill.core.public_collection import (
    MAX_BYTES,
    MAX_CACHE_BYTES,
    MAX_ITEMS,
    bounded_payload,
    cache_path,
    change_counts,
    lockable_path,
    require_portable_address,
)
from quill.core.public_collection import portable_address as public_station_address
from quill.core.public_collection import public_robots_allow as robots_allow
from quill.core.radio.browse_nodes import make_id, split_id
from quill.core.radio.favorites import place_node_id, place_station
from quill.core.radio.models import RadioStation, is_retired_somafm_station
from quill.core.radio.playlist_formats import is_hls_manifest
from quill.core.radio.playlist_import import parse_playlist_file
from quill.core.storage import write_json_atomic

KIND = "followedplaylist"


class FollowError(CodedError):
    code = "QUILL-RADIO-FOLLOWED-PLAYLIST"


def source_url(station: object) -> str:
    kind, args = split_id(place_node_id(station))
    return public_station_address(args[0]) if kind == KIND and len(args) == 1 else ""


def favorite(url: str, name: str) -> RadioStation:
    if not public_station_address(url):
        raise FollowError(
            "Use a public HTTP or HTTPS playlist address without a query or password."
        )
    if not name.strip():
        raise FollowError("Give your followed playlist a name.")
    return place_station(make_id(KIND, url), name.strip(), source="Followed playlist")


@dataclass(frozen=True, slots=True)
class Snapshot:
    stations: tuple[RadioStation, ...]
    timestamp: str
    status: str


def _cache_path(base: Path, url: str) -> Path:
    return cache_path(base, "followed-playlists", url)


def _read(base: Path, url: str) -> Snapshot | None:
    try:
        path = _cache_path(base, url)
        with path.open("rb") as stream:
            data = stream.read(MAX_CACHE_BYTES + 1)
        if len(data) > MAX_CACHE_BYTES:
            return None
        raw = json.loads(data)
        if raw["url"] != url or raw["version"] != 1 or len(raw["stations"]) > MAX_ITEMS:
            return None
        rows = tuple(
            station
            for item in raw["stations"]
            if (station := RadioStation.from_dict(item)) is not None and _allowed(station)
        )
        for station in rows:
            station.playlist_source_url = url
        stamp = datetime.fromisoformat(raw["timestamp"]).isoformat()
        if rows and len(rows) == len(raw["stations"]):
            return Snapshot(rows, stamp, "")
    except (OSError, TypeError, ValueError, KeyError, AttributeError, RecursionError):
        pass
    return None


def _allowed(row: RadioStation) -> bool:
    return bool(public_station_address(row.stream_url)) and not is_retired_somafm_station(
        stream_url=row.stream_url, homepage=row.homepage, source=row.source
    )


def parse_stations(text: str, url: str, *, strict: bool = False) -> tuple[RadioStation, ...]:
    """Use the shared file parsers; never persist credentials or HLS segments."""
    if is_hls_manifest(text):
        raise FollowError("That is one live HLS stream, not a list of stations.")
    parsed = parse_playlist_file(text, url.split("/")[-1])
    if len(parsed) > MAX_ITEMS:
        raise FollowError("The station list is too large.")
    # The parsed rows are new, separate from the user's favorite records.
    rows = tuple(
        RadioStation(
            name=row.name,
            stream_url=row.stream_url,
            source="Followed playlist",
            playlist_source_url=url,
        )
        for row in parsed
        if _allowed(row)
    )
    if not rows:
        raise FollowError("No eligible public stream addresses were found.")
    if strict:
        _validate_complete(text, url, {row.stream_url for row in rows})
    return rows


def _validate_complete(text: str, url: str, addresses: set[str]) -> None:
    """Strict online refresh does not use the salvage behavior of static imports."""
    import re

    from quill.core.radio.playlist_formats import sniff
    from quill.core.safe_xml import ParseError, UnsafeXMLError, fromstring

    kind = sniff(text, url=url)
    raw: list[str] = []
    if kind in {"m3u", "stream", "unknown"}:
        raw = [line.strip().removeprefix("﻿").strip() for line in text.splitlines()]
        raw = [line for line in raw if line and not line.startswith("#")]
    elif kind == "pls":
        raw = re.findall(r"^[ \t]*File[0-9]+[ \t]*=[ \t]*([^\r\n]*)", text, re.I | re.M)
        declared = re.search(r"^[ \t]*NumberOfEntries[ \t]*=[ \t]*([0-9]+)", text, re.I | re.M)
        if declared and (len(declared[1]) > 5 or int(declared[1]) != len(raw)):
            raise FollowError("The playlist response is incomplete.")
    elif kind in {"xspf", "asx"}:
        try:
            root = fromstring(text)
        except (ParseError, UnsafeXMLError, ValueError) as error:
            raise FollowError("The playlist document is incomplete or invalid.") from error
        if kind == "xspf":
            raw = [
                child.text or ""
                for child in root.iter()
                if child.tag.rsplit("}", 1)[-1].lower() == "location"
            ]
        else:
            raw = [
                next((value for key, value in child.attrib.items() if key.lower() == "href"), "")
                for child in root.iter()
                if child.tag.rsplit("}", 1)[-1].lower() == "ref"
            ]
    else:
        raise FollowError("This playlist format is not supported for live following.")
    if set(value.strip() for value in raw) != addresses:
        raise FollowError("The playlist has unsupported or incomplete entries.")


def refresh(base: Path, url: str, *, safe_mode: bool = False) -> Snapshot:
    """Serialize refreshes so an old fetch cannot overwrite a newer snapshot."""
    if not public_station_address(url):
        raise FollowError("The playlist address is not public.")
    if safe_mode:
        return _cached_or_raise(base, url, FollowError("Safe Mode is on."))
    try:
        with serialized_write(lockable_path(base, _cache_path(base, url)), timeout_s=0.2):
            return _refresh_locked(base, url)
    except (OSError, ValueError) as error:
        return _cached_or_raise(base, url, error)


def _cached_or_raise(base: Path, url: str, error: BaseException) -> Snapshot:
    old = _read(base, url)
    if old is not None:
        return Snapshot(
            old.stations,
            old.timestamp,
            f"Could not refresh. Showing last good list from {old.timestamp}.",
        )
    if isinstance(error, FollowError):
        raise error
    raise FollowError("Could not read the playlist.") from error


def _refresh_locked(base: Path, url: str) -> Snapshot:
    """Read and replace under the same process and file lock."""
    if not public_station_address(url):
        raise FollowError("The playlist address is not public.")
    old = _read(base, url)
    try:
        if not robots_allow(url):
            raise FollowError("The publisher asks programs not to read this list.")
        reply = net_public.fetch(
            url,
            max_bytes=MAX_BYTES + 1,
            timeout=8,
            deadline_seconds=18,
            headers={"User-Agent": http_client.user_agent()},
            url_policy=require_portable_address,
            require_pinned=True,
        )
        if reply.status != 200 or len(reply.body) > MAX_BYTES:
            raise FollowError("The playlist could not be read.")
        if not public_station_address(reply.final_url or url):
            raise FollowError("The playlist redirected to a nonportable address.")
        rows = parse_stations(reply.body.decode("utf-8-sig"), url, strict=True)
        when = datetime.now(UTC).isoformat()
        before = {row.stream_url: row.name for row in old.stations} if old else {}
        after = {row.stream_url: row.name for row in rows}
        stored = []
        for row in rows:
            record = row.to_dict()
            record.pop("playlist_source_url", None)  # outer source URL is authoritative
            stored.append(record)
        payload = {"version": 1, "url": url, "timestamp": when, "stations": stored}
        bounded_payload(payload)
        write_json_atomic(_cache_path(base, url), payload, base=base)
        return Snapshot(
            rows,
            when,
            f"Refreshed {len(rows)} stations. {change_counts(before, after)}",
        )
    except (OSError, UnicodeError, ValueError, CodedError) as error:
        return _cached_or_raise(base, url, error)
