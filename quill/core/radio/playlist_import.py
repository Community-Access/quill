"""Parse an M3U / M3U8 playlist into radio stations for import.

:func:`parse_playlist_file` is the Import Stations entry point for every
format (M3U, PLS, XSPF, ASX); the other formats' parsers live in
``playlist_formats``.

Supports both extended M3U (``#EXTM3U`` with ``#EXTINF:<secs>,<Name>`` lines
naming each entry) and plain M3U (one stream URL per line). Only http(s) stream
URLs are taken; comments, blank lines, and non-network entries are ignored. A
URL with no ``#EXTINF`` name gets a readable fallback derived from its host.

Pure and wx-free so it is unit-tested without files or a UI.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from typing import Any
from urllib.parse import urlparse

from quill.core.radio.models import RadioStation
from quill.core.radio.playlist_formats import (
    PlaylistFormatError,
    parse_playlist,
    sniff,
    split_url,
)

__all__ = [
    "IMPORT_WILDCARD",
    "PlaylistFormatError",
    "dedup_key",
    "parse_m3u",
    "parse_playlist_file",
    "parse_playlist_with_report",
    "read_playlist_file",
    "read_playlist_with_report",
    "split_new_and_duplicates",
]


def _name_from_url(url: str) -> str:
    """A readable fallback station name from a stream URL (its host)."""
    parts = split_url(url)
    host = (parts.hostname if parts else None) or url
    return host[4:] if host.startswith("www.") else host


def parse_m3u(text: str) -> list[RadioStation]:
    """Parse M3U/M3U8 *text* into a list of :class:`RadioStation`.

    Extended-M3U ``#EXTINF:...,Name`` lines name the following URL; a bare URL
    line with no preceding ``#EXTINF`` is named after its host. Duplicate stream
    URLs are collapsed (first name wins). Non-http(s) lines are skipped.
    """
    stations: list[RadioStation] = []
    seen: set[str] = set()
    pending_name = ""
    for raw in text.splitlines():
        line = raw.strip().removeprefix("\ufeff").strip()
        if not line:
            continue
        if line.upper().startswith("#EXTINF"):
            # "#EXTINF:<duration>,<Name>" -- the name is everything after the
            # first comma; duration/attributes before it are ignored.
            _, _, after_colon = line.partition(":")
            pending_name = after_colon.split(",", 1)[1].strip() if "," in after_colon else ""
            continue
        if line.startswith("#"):
            continue  # other directives / comments
        if not line.lower().startswith(("http://", "https://")) or split_url(line) is None:
            pending_name = ""  # "http://[abc" costs its own line, not the file (#4697)
            continue
        if line in seen:
            pending_name = ""
            continue
        seen.add(line)
        stations.append(RadioStation(name=pending_name or _name_from_url(line), stream_url=line))
        pending_name = ""
    return stations


#: The Import Stations file-dialog filter. Until 2026-09-25 it offered only
#: M3U/M3U8 while PLS, XSPF and ASX parsers sat unused in ``playlist_formats``
#: -- and a "Listen Live" link a listener saved is as likely to be one of those.
#: ``*.xspf.txt`` is there because that is what an XSPF becomes when it is
#: attached to a GitHub issue or an email that refuses ``.xspf`` (#1691); the
#: body is sniffed, so the extra ``.txt`` changes nothing once it is chosen.
IMPORT_WILDCARD = (
    "Playlists (*.m3u;*.m3u8;*.pls;*.xspf;*.asx;*.wax;*.wvx)"
    "|*.m3u;*.m3u8;*.pls;*.xspf;*.xspf.txt;*.asx;*.wax;*.wvx"
    "|M3U playlist (*.m3u;*.m3u8)|*.m3u;*.m3u8"
    "|PLS playlist (*.pls)|*.pls"
    "|XSPF playlist (*.xspf)|*.xspf;*.xspf.txt"
    "|ASX playlist (*.asx;*.wax;*.wvx)|*.asx;*.wax;*.wvx"
    "|StreamSift shared favorites (*.json)|*.json"
    "|All files (*.*)|*.*"
)


@dataclass(frozen=True, slots=True)
class PlaylistImportReport:
    """Playable stations and Victor directory entries needing a replacement."""

    stations: list[RadioStation]
    ootunes_names: tuple[str, ...] = ()


def parse_playlist_with_report(text: str, filename: str = "") -> PlaylistImportReport:
    """Parse once, retaining the names of Victor's directory-only entries."""
    name = PureWindowsPath(filename).name if filename else ""
    if sniff(text, url=name) == "xspf":
        from quill.core.radio.xspf import parse_xspf_entries, stations_from_entries

        entries = parse_xspf_entries(text)
        names = tuple(
            entry.title or entry.annotation or "Unnamed station"
            for entry in entries
            if entry.location.strip().casefold() == "ootunes"
        )
        return PlaylistImportReport(stations_from_entries(entries), names)
    return PlaylistImportReport(parse_playlist_file(text, filename))


def read_playlist_with_report(path: Path) -> PlaylistImportReport:
    """Read a playlist and retain directory-only entries for review."""
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    return parse_playlist_with_report(text, path.name)


def parse_playlist_file(text: str, filename: str = "") -> list[RadioStation]:
    """Stations from an imported playlist file of any supported format (pure).

    Dispatches through ``playlist_formats.sniff`` -- body first, then the
    file's extension -- so a PLS saved as ``.m3u`` still imports. Two cases the
    sniffer would otherwise drop: a plain M3U with no ``#EXTM3U`` header and an
    unfamiliar name looks like a bare stream, so it falls back to
    :func:`parse_m3u`; an HLS manifest is never a station list and yields
    nothing. Hostile XML raises ``playlist_formats.PlaylistFormatError``.
    """
    name = PureWindowsPath(filename).name if filename else ""
    kind = sniff(text, url=name)
    if kind == "m3u8-hls":
        return []
    if kind in ("stream", "unknown"):
        return parse_m3u(text)
    return parse_playlist(text, url=name)


def read_playlist_file(path: Path) -> list[RadioStation]:
    """Read *path* and parse it with :func:`parse_playlist_file`.

    Raises ``OSError`` when the file cannot be read and
    :class:`PlaylistFormatError` for hostile XML; the importer reports both.
    """
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    return parse_playlist_file(text, path.name)


def dedup_key(station: RadioStation) -> str:
    """The identity a favorite is matched on: its uuid, else its stream URL."""
    return station.station_uuid or station.stream_url


def split_new_and_duplicates(
    stations: list[RadioStation], existing_keys: set[str]
) -> tuple[list[RadioStation], list[RadioStation]]:
    """Partition parsed *stations* into (new, duplicates) against the set of
    keys already in the favorites (``dedup_key`` of every current favorite), so
    the importer can ask the listener how to handle the overlap."""
    new: list[RadioStation] = []
    duplicates: list[RadioStation] = []
    for station in stations:
        (duplicates if dedup_key(station) in existing_keys else new).append(station)
    return new, duplicates


def import_streamsift_shared_folder(folder: Path, store: object) -> int:
    """Import a read-only StreamSift v1 snapshot through the Favorites store."""
    import json
    from dataclasses import replace
    from uuid import NAMESPACE_URL, UUID, uuid5

    from quill.core.radio.favorites import RadioFavoritesStore

    if not isinstance(store, RadioFavoritesStore):
        raise TypeError("Expected a radio favorites store")
    if folder.name.casefold() != "streamsift shared favourites":
        folder = folder / "StreamSift Shared Favourites"
    history: dict[UUID, tuple[set[UUID], list[Any]]] = {}
    total_bytes = 0
    for path in folder.glob("*.json"):
        try:
            revision = UUID(hex=path.stem)
        except ValueError:
            continue
        if revision.hex != path.stem.casefold():
            continue
        with path.open("rb") as stream:
            data = stream.read(4 * 1024 * 1024 + 1)
        total_bytes += len(data)
        if len(data) > 4 * 1024 * 1024 or total_bytes > 64 * 1024 * 1024 or len(history) >= 2048:
            raise PlaylistFormatError("StreamSift history is too large.")
        try:
            row = json.loads(data)
            if row["Version"] != 1 or UUID(row["Id"]) != revision:
                raise ValueError
            if not isinstance(row["Parents"], list) or not isinstance(row["Groups"], list):
                raise ValueError
            if revision in history:
                raise ValueError
            history[revision] = ({UUID(parent) for parent in row["Parents"]}, row["Groups"])
        except (KeyError, TypeError, ValueError, RecursionError) as exc:
            raise PlaylistFormatError("Invalid StreamSift favorites history.") from exc
    if not history:
        raise PlaylistFormatError("No StreamSift shared favorites history was found.")
    parents = {parent for links, _ in history.values() for parent in links}
    heads = history.keys() - parents
    if parents - history.keys() or len(heads) != 1:
        raise PlaylistFormatError("Finish syncing and resolve conflicts in StreamSift first.")
    from graphlib import CycleError, TopologicalSorter

    try:
        tuple(TopologicalSorter({key: links for key, (links, _) in history.items()}).static_order())
    except CycleError as exc:
        raise PlaylistFormatError("Invalid StreamSift favorites history.") from exc
    # Validate the entire snapshot before touching the destination.
    batches = []
    try:
        for group in history[next(iter(heads))][1]:
            name = group["Key"]
            if not isinstance(name, str) or any(ord(char) < 32 for char in name):
                raise ValueError
            # StreamSift names are flat; don't turn a literal slash into nesting.
            name = name.strip().replace("/", "／")
            if not isinstance(group["Stations"], list):
                raise ValueError
            stations = []
            for source in group["Stations"]:
                url = source["Url"]
                title = source["Name"]
                parts = urlparse(url)
                if (
                    not isinstance(title, str)
                    or not isinstance(url, str)
                    or (
                        parts.scheme != "https"
                        or not parts.hostname
                        or parts.username
                        or parts.password
                        or parts.query
                        or parts.fragment
                        or any(ord(char) < 33 for char in url)
                    )
                ):
                    raise ValueError
                stations.append(RadioStation(name=title or _name_from_url(url), stream_url=url))
            batches.append((name, stations))
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        raise PlaylistFormatError("Invalid StreamSift favorites snapshot.") from exc
    seen = {(row.folder.casefold(), row.station.stream_url) for row in store.favorites}
    added = 0
    for name, stations in batches:
        for station in stations:
            membership = (name.casefold(), station.stream_url)
            if membership in seen:
                continue
            # QUILL keys must remain unique even if a station belongs to two folders.
            key = "streamsift-" + str(uuid5(NAMESPACE_URL, repr(membership)))
            if store.add(replace(station, station_uuid=key), folder=name, custom=True):
                seen.add(membership)
                added += 1
    return added
