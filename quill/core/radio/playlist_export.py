"""Export radio favorites to a playlist (#1249).

The writer counterpart to :mod:`quill.core.radio.playlist_import` and
:mod:`quill.core.radio.playlist_formats`. Serializes a list of
:class:`~quill.core.radio.favorites.FavoriteStation` to extended-M3U, PLS,
XSPF, or ASX text so a listener can hand their stations to any media player, share
them, or back them up outside Quill Radio.

Keep the same playable entries across all four formats and the save dialogs.

Pure and wx-free so it is unit-tested without files or a UI.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlsplit
from xml.sax.saxutils import escape, quoteattr

from quill.core.radio.favorites import FavoriteStation, is_place

# Labels may be normalized, but never rewrite the middle of a stream address.
_INVALID_TEXT = re.compile(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]")


def playlist_url(value: str) -> str:
    """Return one intact address, or an empty string when it cannot round-trip."""
    url = (value or "").strip()
    if _INVALID_TEXT.search(url) or any(c.isspace() for c in url):
        return ""
    return url


# Export is an explicit, local file operation, not a remote sync or fetch.
# These names identify ordinary station selectors, not accounts or signatures.
# Unknown query fields remain excluded rather than guessing which are secrets.
_PUBLIC_SELECTOR_KEYS = frozenset({
    "station",
    "stationid",
    "stationcallsign",
    "stid",
    "style",
    "channel",
    "stream",
    "mount",
    "mp",
    "format",
    "fmt",
    "codec",
    "bitrate",
    "quality",
    "type",
    "edition",
    "version",
    "id",
})
_SELECTOR_VALUE = re.compile(r"[a-zA-Z0-9._ /+-]{1,128}\Z")


def public_export_address(value: str) -> str:
    """Known public station selection parameters survive an explicit local export.

    No DNS or provider requests occur. The exact original URL survives; public
    collection and sync policies remain stricter and never use this helper.
    """
    from quill.core import net_public

    url = playlist_url(value)
    if not url:
        return ""
    try:
        parts = net_public.check_url(url)
        if parts.fragment:
            return ""
        if parts.query:
            fields = parse_qsl(
                parts.query, keep_blank_values=True, strict_parsing=True, max_num_fields=16
            )
            if not fields or any(
                key.casefold() not in _PUBLIC_SELECTOR_KEYS or not _SELECTOR_VALUE.fullmatch(val)
                for key, val in fields
            ):
                return ""
    except (OSError, ValueError):
        return ""
    return url


def portable_favorites(favorites: Iterable[FavoriteStation]) -> list[FavoriteStation]:
    """A public export may not carry credentials, temporary query tokens, or private links."""
    from dataclasses import replace

    from quill.core.public_collection import portable_address as public_station_address
    from quill.core.radio.models import is_retired_somafm_station
    from quill.core.radio.public_audio_session import is_followed_row, is_guarded_session

    result = []
    for item in favorites:
        station = item.station
        if (
            is_place(station)
            or station.is_recording
            or is_followed_row(station)
            or is_guarded_session(station)
            or not public_export_address(station.stream_url)
            or is_retired_somafm_station(
                stream_url=station.stream_url, homepage=station.homepage, source=station.source
            )
        ):
            continue
        result.append(
            replace(
                item,
                station=replace(
                    station,
                    homepage=public_station_address(station.homepage),
                    favicon=public_station_address(station.favicon),
                ),
            )
        )
    return result


def skipped_streams(count: int) -> str:
    """Append an honest count when an export omits unusable addresses."""
    if not count:
        return ""
    noun = "stream" if count == 1 else "streams"
    return f" Skipped {count} {noun} without a usable address."


def _clean_label(text: str) -> str:
    """A single-line label safe for an ``#EXTINF`` line (no embedded newlines)."""
    return " ".join(_INVALID_TEXT.sub(" ", text or "").split())


def export_m3u(favorites: Iterable[FavoriteStation]) -> str:
    """Serialize *favorites* to extended-M3U (``#EXTM3U``) playlist text.

    Each favorite becomes an ``#EXTINF:-1,<label>`` line -- using the favorite's
    ``display_label`` so a custom name is honored -- followed by its stream URL.
    Favorites without a playable stream URL are skipped. M3U is flat, so folder
    structure is not represented (matching how :func:`parse_m3u` discards it on
    import). The result round-trips through ``parse_m3u``.
    """
    lines = ["#EXTM3U"]
    for fav in favorites:
        url = playlist_url(fav.station.stream_url)
        if not url:
            continue
        lines.append(f"#EXTINF:-1,{_clean_label(fav.display_label)}")
        lines.append(url)
    return "\n".join(lines) + "\n"


def _playable_entries(favorites: Iterable[FavoriteStation]) -> list[tuple[str, str]]:
    """``(label, url)`` for every favorite that has a stream to export."""
    entries: list[tuple[str, str]] = []
    for fav in favorites:
        url = playlist_url(fav.station.stream_url)
        if url:
            entries.append((_clean_label(fav.display_label), url))
    return entries


def export_pls(favorites: Iterable[FavoriteStation]) -> str:
    """Serialize *favorites* to PLS (``[playlist]``) text.

    The format most SHOUTcast and Icecast servers hand out, so a listener's
    exported favorites drop straight into the players that expect it. Entries
    are numbered from 1, each with a ``File``/``Title``/``Length`` triple;
    ``Length=-1`` is the conventional "live stream, unknown length". The
    trailing ``NumberOfEntries`` and ``Version=2`` are both required by strict
    readers. Round-trips through :func:`playlist_formats.parse_pls`.
    """
    entries = _playable_entries(favorites)
    lines = ["[playlist]"]
    for index, (label, url) in enumerate(entries, start=1):
        lines.append(f"File{index}={url}")
        lines.append(f"Title{index}={label}")
        lines.append(f"Length{index}=-1")
    lines.append(f"NumberOfEntries={len(entries)}")
    lines.append("Version=2")
    return "\n".join(lines) + "\n"


def export_xspf(
    favorites: Iterable[FavoriteStation], *, title: str = "Quill Radio Favorites"
) -> str:
    """Serialize *favorites* to XSPF text.

    Xiph's own playlist format, which is what ``dir.xiph.org`` serves and what
    several open-source players prefer. Text is XML-escaped rather than
    hand-quoted, because a station name containing ``&`` is ordinary and a
    playlist that breaks on one is not. Round-trips through
    :func:`playlist_formats.parse_xspf`.
    """
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<playlist version="1" xmlns="http://xspf.org/ns/0/">',
        f"  <title>{escape(_clean_label(title))}</title>",
        "  <trackList>",
    ]
    for fav in favorites:
        url = playlist_url(fav.station.stream_url)
        if not url:
            continue
        lines.append("    <track>")
        lines.append(f"      <location>{escape(url)}</location>")
        lines.append(f"      <title>{escape(_clean_label(fav.display_label))}</title>")
        # The home page and logo travel too (#1691): they are the spec's
        # <info> and <image>, and our own importer reads them back.
        homepage = playlist_url(fav.station.homepage)
        if homepage.lower().startswith(("http://", "https://")):
            lines.append(f"      <info>{escape(homepage)}</info>")
        favicon = playlist_url(fav.station.favicon)
        if favicon.lower().startswith(("http://", "https://")):
            lines.append(f"      <image>{escape(favicon)}</image>")
        lines.append("    </track>")
    lines.append("  </trackList>")
    lines.append("</playlist>")
    return "\n".join(lines) + "\n"


@dataclass(frozen=True, slots=True)
class VictorExportRow:
    """A favorite and the reason it can or cannot be offered for export."""

    favorite: FavoriteStation
    available: bool
    description: str


def victor_export_rows(
    favorites: Iterable[FavoriteStation], *, public_only: bool = False
) -> list[VictorExportRow]:
    """Describe candidates without contacting the addresses or claiming they play."""
    rows: list[VictorExportRow] = []
    seen: set[str] = set()
    for favorite in favorites:
        station = favorite.station
        url = playlist_url(station.stream_url)
        if is_place(station):
            reason = "browse place, not a stream"
        elif station.stream_url.strip().casefold() == "ootunes":
            reason = "ooTunes directory entry, no direct address"
        elif station.is_recording:
            reason = "recording, not an Internet Radio station"
        elif not url:
            reason = "no usable address"
        elif public_only and not portable_favorites([favorite]):
            reason = "not a portable public stream address"
        else:
            try:
                parts = urlsplit(url)
                valid = parts.scheme.lower() in ("http", "https") and bool(parts.hostname)
            except ValueError:
                valid = False
            if not valid:
                reason = "local file or unsupported address"
            else:
                duplicate = url in seen
                seen.add(url)
                detail = "duplicate address; " if duplicate else ""
                rows.append(VictorExportRow(favorite, True, f"{detail}playback not verified"))
                continue
        rows.append(VictorExportRow(favorite, False, reason))
    return rows


def selected_victor_favorites(
    rows: list[VictorExportRow], selections: Iterable[int]
) -> list[FavoriteStation]:
    """Keep selected candidates in display order, collapsing duplicate addresses."""
    selected = set(selections)
    seen: set[str] = set()
    result: list[FavoriteStation] = []
    for index, row in enumerate(rows):
        if index not in selected or not row.available:
            continue
        url = playlist_url(row.favorite.station.stream_url)
        if url not in seen:
            seen.add(url)
            result.append(row.favorite)
    return result


def export_asx(favorites: Iterable[FavoriteStation]) -> str:
    """Serialize *favorites* to ASX text.

    Included for symmetry with the reader, and because the older players still
    in use by some radio reading services read ASX and nothing newer. The href
    is attribute-quoted properly, which much real-world ASX is not.
    Round-trips through :func:`playlist_formats.parse_asx`.
    """
    lines = ['<ASX version="3.0">', "  <TITLE>Quill Radio Favorites</TITLE>"]
    for label, url in _playable_entries(favorites):
        lines.append("  <ENTRY>")
        lines.append(f"    <TITLE>{escape(label)}</TITLE>")
        lines.append(f"    <REF HREF={quoteattr(url)} />")
        lines.append("  </ENTRY>")
    lines.append("</ASX>")
    return "\n".join(lines) + "\n"


#: Export formats offered by "Export Favorites as...", in menu order:
#: ``(label, file extension, writer)``. One registry so the menu, the file
#: dialog's wildcard, and the writer cannot drift apart.
PlaylistWriter = Callable[[Iterable[FavoriteStation]], str]

EXPORT_FORMATS: tuple[tuple[str, str, PlaylistWriter], ...] = (
    ("Extended M3U", "m3u", export_m3u),
    ("PLS", "pls", export_pls),
    ("XSPF", "xspf", export_xspf),
    ("ASX", "asx", export_asx),
)


def export_as(kind: str, favorites: Iterable[FavoriteStation]) -> str:
    """Serialize *favorites* in the format named by *kind* (its extension).

    Unknown kinds fall back to M3U rather than raising: an export that silently
    produces the wrong extension is bad, but an export command that throws in
    a file dialog is worse.
    """
    for _label, extension, writer in EXPORT_FORMATS:
        if extension == kind.strip().lower().lstrip("."):
            return writer(favorites)
    return export_m3u(favorites)
