"""Fanning one typed search out across every enabled directory.

Lifted out of :mod:`quill.ui.radio.station_browser_dialog` when the aggressive
query fan-out landed (2026-09-14): the dialog was at its GATE-11 ceiling, and
the rule there is to extract rather than to raise the number. Nothing about the
search changed in the move -- the order of the sources, their failure
tolerance, and which ones a country-only query skips are all exactly as they
were.

The one thing worth reading twice is how much of this is *not* a network call
per source. Three of the lanes -- the local catalog, NOAA Weather Radio and the
Radio Reading Services list -- answer from data already on the machine, which
is why they ride along unconditionally: they cost nothing and they are the
lanes that still work when the connection does not.

wx-free: *host* is the station browser, consulted only for which sources are
switched on and for the Spotify client it owns.
"""

from __future__ import annotations

from typing import Any

from quill.core.error_codes import CodedError
from quill.core.radio import (
    curated_networks,
    iprd,
    iptv,
    laut_fm,
    live365,
    one_eighty_one,
    radio_paradise,
    shoutcast,
)
from quill.core.radio.directory_search import (
    directory_provider_stations,
    iheart_variants,
    radio_browser_variants,
    reading_services_search_stations,
    tunein_variants,
    wxindex_search_stations,
)
from quill.core.radio.models import RadioStation
from quill.core.radio.search_article import shorter_name_note, without_article
from quill.core.radio.spotify_search import spotify_search_stations, youtube_search_stations

__all__ = ["answered_query", "run_search", "run_search_or_shorter", "with_note"]


def run_search(
    host: Any,
    *,
    name: str,
    tag: str,
    country: str,
    limit: int,
    safe_mode: bool = False,
) -> tuple[list[RadioStation], list[RadioStation]]:
    """Every enabled directory, searched for *name*/*tag*/*country*.

    Returns ``(radio, extras)`` -- the Radio Browser page (with the local
    catalog's rows in front of it) and everything the blended directories
    added -- because the caller merges and ranks the two lists with the source
    priority that order encodes.

    Runs on a worker thread: it must never touch wx, and it must never raise
    except when the search genuinely has nothing to show.
    """
    # The catalog lane (quill/ui/radio/catalog_search.py): local FTS
    # answers in ~1 ms, so an outage costs live rows, not the search.
    from quill.ui.radio.catalog_search import catalog_search_rows

    catalog_rows = catalog_search_rows(getattr(host, "_catalog", None), name, limit=limit)
    try:
        # The variant fan-out: what was typed, then the other spellings
        # of it, then the same query narrowed to the place it named.
        radio = (
            radio_browser_variants(
                name,
                tag=tag,
                country=country,
                limit=limit,
                safe_mode=safe_mode,
            )
            if host._source_on("radio_browser")
            else []
        )
    except Exception:
        if not catalog_rows:
            raise
        radio = []  # offline: the catalog carries the search
    radio = catalog_rows + radio
    # Blended in after the RadioBrowser page, each failure-tolerant so
    # one down source never blanks the list. Name/tag searches only:
    # these directories have no country field of their own, so a
    # country-only query skips them rather than returning noise. They
    # ride along with the first RadioBrowser page; "More Stations" pages
    # RadioBrowser alone.
    extras: list[RadioStation] = []
    query = name or tag
    if query:
        if host._source_on("tunein"):
            extras += tunein_variants(query, safe_mode=safe_mode)
        # SHOUTcast, Live365 and Radio Paradise each swallow their own
        # errors and return [], so they ride along without a try block
        # -- the same contract tunein_search_stations honours above.
        if host._source_on("shoutcast"):
            extras += shoutcast.search_stations(query, safe_mode=safe_mode)
        if host._source_on("live365"):
            extras += live365.search_stations(query, safe_mode=safe_mode)
        if host._source_on("radioparadise"):
            extras += radio_paradise.search_stations(query, safe_mode=safe_mode)
        # The two whole networks (2026-10-25). Each raises its own error on a
        # failed fetch; a network that cannot answer leaves the rest intact.
        for source_id, network in (("181fm", one_eighty_one), ("lautfm", laut_fm)):
            if host._source_on(source_id):
                try:
                    extras += network.search_stations(query, safe_mode=safe_mode)
                except CodedError:
                    pass
        # IPRD swallows its own errors and returns [] (2026-11-07); the
        # curated networks read a bundled table and make no request at all.
        if host._source_on("iprd"):
            extras += iprd.search_stations(query, safe_mode=safe_mode)
        if host._source_on("networks"):
            extras += curated_networks.search_stations(query)
        if host._source_on("tv"):
            extras += iptv.search_stations(query, safe_mode=safe_mode)
        # NOAA Weather Radio: a SAME code, callsign, or "County, ST"/state
        # query resolves to authoritative stations; anything else just
        # comes back empty, so this rides along unconditionally.
        if host._source_on("wxindex"):
            extras += wxindex_search_stations(query, safe_mode=safe_mode)
        # Radio Reading Services: a name/tag/state match against the
        # curated ~20-service list; empty for anything else, so this
        # rides along unconditionally too.
        if host._source_on("reading_services"):
            extras += reading_services_search_stations(query, safe_mode=safe_mode)
        # Enabled Quillin radio.directory providers (#3402): local rows, no
        # request of their own, and nothing at all in Safe Mode.
        extras += directory_provider_stations(query, safe_mode=safe_mode)
        # Spotify: search is open to every account tier, so these rows
        # ride along whenever the user has connected Spotify. They stay
        # useful on a free account -- Enter needs Premium, but "Open
        # Website" opens the track in Spotify's own app, where a free
        # account plays it normally.
        if host._source_on("spotify"):
            extras += spotify_search_stations(
                query,
                client=host._spotify_client(),
                safe_mode=safe_mode,
            )
        # YouTube: yt-dlp's keyless ytsearch, the same extraction route
        # FreeTube/NewPipe/Invidious use. Each row is a page URL, so it
        # becomes an ordinary station you can play, favorite and record.
        if host._source_on("youtube"):
            extras += youtube_search_stations(query, safe_mode=safe_mode)
    if name and host._source_on("iheart"):
        # iHeart's own relevance search (two GETs, ranked, streams
        # embedded); the sitemap-index route this replaced is retired
        # in directory_search's history.
        extras += iheart_variants(name, safe_mode=safe_mode)
    # What is known about a station, not only its name: the stations you
    # tagged and the flagships of the teams the query names. In front of the
    # other extras so the row that says why it was found is the one kept.
    from quill.ui.radio.station_lookup_lane import lane_rows

    extras = lane_rows(host, name or tag, safe_mode=safe_mode) + extras
    return radio, extras


def run_search_or_shorter(
    host: Any, *, name: str, **rest: Any
) -> tuple[list[RadioStation], list[RadioStation]]:
    """:func:`run_search`, and once more without a leading article if it found nothing.

    Runs on a worker thread. What matched is left on *host* for the UI thread,
    which collects it with :func:`answered_query`.
    """
    host._search_shorter = None
    radio, extras = run_search(host, name=name, **rest)
    shorter = without_article(name)
    if radio or extras or not shorter:
        return radio, extras
    radio, extras = run_search(host, name=shorter, **rest)
    if radio or extras:
        host._search_shorter = (name, shorter)
    return radio, extras


def answered_query(host: Any, query: str) -> str:
    """The name the results are for; the next page and the ranking must use it."""
    typed, shorter = getattr(host, "_search_shorter", None) or ("", "")
    host._search_shorter = None
    matched = bool(shorter) and typed == query
    host._search_note = shorter_name_note(typed, shorter) if matched else ""
    return shorter if matched else query


def with_note(host: Any, said: str) -> str:
    """*said*, after the one sentence that names the shorter search, if it was used."""
    return f"{getattr(host, '_search_note', '')}{said}"
