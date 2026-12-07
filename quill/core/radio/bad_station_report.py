"""Compose a pre-filled "this station will not play" bug report (#1218).

A user hit a station (e.g. WAAI 100.9) that would not play and asked for a way
to report bad stations from inside the app. RadioBrowser already hides stations
its own checker believes are dead (``hidebroken=true``), so a station that plays
for the directory but fails for one listener still shows up -- the listener is
the only one who can flag it.

This module turns a :class:`~quill.core.radio.models.RadioStation` into a
``(summary, body)`` pair for the existing Report a Bug flow. It is pure and
wx-free so the wording is unit-testable; the UI wiring lives in the app shell
and the Radio frame's menus. The body carries only station metadata (never the
user's name, email, or paths), so it is safe to drop straight onto the clipboard
or into a browser issue form.

That holds only because the two addresses are cleaned first (:func:`report_url`).
A row from a subscribed podcast carries the feed address as its homepage and
the episode's audio address as its stream, and a private or patron feed keeps
its secret in exactly those: ``user:password@`` before the host, or a token in
the query string. Until 2026-12 both went into the report whole (review #3555).
"""

from __future__ import annotations

import urllib.parse

from quill.core.radio.models import RadioStation

#: Query fields whose value is a credential wherever it appears.
_SECRET_QUERY_FIELDS = frozenset({
    "key",
    "apikey",
    "api_key",
    "code",
    "sig",
    "sas",
    "signature",
    "token",
    "access_token",
    "auth",
    "password",
    "pass",
    "pw",
    "secret",
    "session",
    "sid",
})


def _without_secret_values(query: str) -> str:
    """*query* with the value of every secret-named field replaced."""
    if not query:
        return ""
    pairs = urllib.parse.parse_qsl(query, keep_blank_values=True)
    if not any(name.lower() in _SECRET_QUERY_FIELDS and value for name, value in pairs):
        return query  # nothing to hide: leave it exactly as the station wrote it
    return urllib.parse.urlencode(
        [
            (name, "[REDACTED]" if name.lower() in _SECRET_QUERY_FIELDS and value else value)
            for name, value in pairs
        ],
        safe="/:[]",
    )


def _is_podcast_source(source: str) -> bool:
    from quill.core.podcasts.radio_listens import PODCAST_EPISODE_SOURCES

    return source in PODCAST_EPISODE_SOURCES


def report_url(url: str, *, source: str = "") -> str:
    """*url* as a report may carry it: no sign-in, no secret query value.

    ``user:password@`` is always cut. For a podcast row the whole query string
    and fragment go too -- a private feed's token has no fixed name to look for
    -- and for a station only the values of secret-named fields do, because a
    station's query (``?mp=/stream``) is often what triage needs.
    """
    text = (url or "").strip()
    # An address written without its scheme (user:secret@host/feed) has no
    # netloc for urlsplit to find, so the sign-in would ride through in the
    # path; read it as the host it is, and give the scheme-less form back.
    bare = "://" not in text and not text.startswith("//")
    try:
        parts = urllib.parse.urlsplit(f"//{text}" if bare else text)
    except ValueError:
        return "(address withheld: it could not be read)" if text else ""
    host = parts.netloc.rsplit("@", 1)[-1]
    if _is_podcast_source(source):
        cleaned = urllib.parse.urlunsplit((parts.scheme, host, parts.path, "", ""))
    else:
        query = _without_secret_values(parts.query)
        cleaned = urllib.parse.urlunsplit((parts.scheme, host, parts.path, query, parts.fragment))
    return cleaned.removeprefix("//") if bare else cleaned


def build_bad_station_report(station: RadioStation) -> tuple[str, str]:
    """Return ``(summary, body)`` describing *station* as a non-playing station.

    ``summary`` is a short issue title; ``body`` is a plain-text block a user can
    submit as-is. Only fields the station actually carries are included, so a
    sparse favorite doesn't produce a wall of empty labels.
    """
    name = station.name or "Unknown station"
    summary = f"Bad station: {station.display_name}"

    lines = ["This station would not play.", "", f"Station: {station.display_name}"]
    if station.source:
        lines.append(f"Source: {station.source}")
    if station.station_uuid:
        lines.append(f"Station UUID: {station.station_uuid}")
    # The stream URL is the single most useful field for triage, so include it
    # even when blank (its absence is itself a clue that resolution failed).
    stream_url = report_url(station.stream_url, source=station.source)
    lines.append(f"Stream URL: {stream_url or '(none resolved)'}")
    if station.codec or station.bitrate_kbps:
        fmt = " ".join(
            part
            for part in (
                station.codec,
                f"{station.bitrate_kbps} kbps" if station.bitrate_kbps else "",
            )
            if part
        )
        lines.append(f"Format: {fmt}")
    if station.homepage:
        lines.append(f"Homepage: {report_url(station.homepage, source=station.source)}")
    lines.append("")
    lines.append(f"Please look into why {name} will not play.")
    return summary, "\n".join(lines)
