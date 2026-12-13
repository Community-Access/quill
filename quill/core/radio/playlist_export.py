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
from xml.sax.saxutils import escape, quoteattr

from quill.core.radio.favorites import FavoriteStation

# Labels may be normalized, but never rewrite the middle of a stream address.
_INVALID_TEXT = re.compile(r"[\x00-\x1f\x7f-\x9f\ud800-\udfff\ufffe\uffff]")


def playlist_url(value: str) -> str:
    """Return one intact address, or an empty string when it cannot round-trip."""
    url = (value or "").strip()
    if _INVALID_TEXT.search(url) or any(c.isspace() for c in url):
        return ""
    return url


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


def export_xspf(favorites: Iterable[FavoriteStation]) -> str:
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
        "  <title>Quill Radio Favorites</title>",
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
