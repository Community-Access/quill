"""The network half of Feed Repair: the six questions :mod:`feed_repair` asks.

Each answer comes through an egress site Cast already has, so a repair adds no
new way out of the machine except one: opening a candidate's newest episode
(:func:`check_feed`), which goes through the same episode connection Cast's
downloads use and reads only its first kilobyte.

* Podcast Index, by the old feed address and by ``podcastGuid``: the signed
  catalogue client (:mod:`quill.core.podcasts.podcast_index`).
* Apple, by iTunes ID: :func:`quill.core.podcasts.apple_podcasts.resolve_feed_url`.
* The show's website: :func:`quill.core.net_public.fetch`, public addresses
  only, a bounded read.
* Title searches: the two directory searches Add Podcast already uses.
* A candidate: :func:`quill.core.podcasts.feed_reader.fetch_and_parse_feed`.

Every function refuses in Safe Mode, through the clients it calls.
wx-free, strict-typed.
"""

from __future__ import annotations

import re
import urllib.error
import urllib.parse
import urllib.request

from quill.core import http_client, net_public
from quill.core.display_text import decode_entities
from quill.core.podcasts.feed_repair import (
    INDEX_TITLE,
    ITUNES_TITLE,
    CandidateCheck,
    DirectoryRecord,
    Sources,
    TitleMatch,
)

__all__ = [
    "check_feed",
    "directory_record",
    "feed_for_guid",
    "feed_for_itunes_id",
    "homepage_feeds",
    "live_sources",
    "newest_episodes_gone",
    "title_search",
]

#: How much of a show's web page is read looking for its feed link.
_PAGE_BYTES = 600_000
_TIMEOUT = 20.0
#: Newest episodes tried before a candidate counts as "no episode downloads".
_EPISODES_TRIED = 2
_LINK = re.compile(r"<link\b[^>]*>", re.IGNORECASE)


def _text(value: object) -> str:
    return (
        str(value).strip() if isinstance(value, (str, int)) and not isinstance(value, bool) else ""
    )


def directory_record(feed_url: str) -> DirectoryRecord | None:
    """Podcast Index's record for *feed_url*, or None when it has none."""
    from quill.core.podcasts.podcast_index import PodcastIndexError
    from quill.core.podcasts.podcast_index_catalog import feed_record

    try:
        row = feed_record(feed_url)
    except PodcastIndexError as error:
        # The index answers an address it has never seen with HTTP 400 ("feed
        # url not found"): that is "no record", not "no answer".
        if "HTTP Error 400" in str(error) or "HTTP Error 404" in str(error):
            return None
        raise
    if not row:
        return None
    return DirectoryRecord(
        feed_url=_text(row.get("url")),
        title=_text(row.get("title")),
        author=_text(row.get("author")) or _text(row.get("ownerName")),
        homepage=_text(row.get("link")),
        itunes_id=_text(row.get("itunesId")),
        podcast_guid=_text(row.get("podcastGuid")),
    )


def feed_for_guid(guid: str) -> str:
    """The feed Podcast Index has for a Podcasting 2.0 ``podcastGuid``."""
    from quill.core.podcasts.podcast_index_catalog import feed_record_by_guid

    row = feed_record_by_guid(guid)
    return _text(row.get("url")) if row else ""


def feed_for_itunes_id(itunes_id: str) -> str:
    """The feed Apple lists for an iTunes collection ID."""
    from quill.core.podcasts.apple_podcasts import resolve_feed_url

    return resolve_feed_url(itunes_id)


def feed_links(page: bytes, base_url: str) -> list[str]:
    """The feed addresses a web page advertises (pure)."""
    found: list[str] = []
    for tag in _LINK.findall(page.decode("utf-8", errors="replace")):
        if not re.search(r"""rel\s*=\s*["']?alternate""", tag, re.IGNORECASE):
            continue
        if not re.search(r"(rss|atom)\+xml", tag, re.IGNORECASE):
            continue
        href = re.search(r"""href\s*=\s*["']([^"']+)""", tag, re.IGNORECASE)
        if not href:
            continue
        url = urllib.parse.urljoin(base_url, decode_entities(href.group(1)).strip())
        # A blog's comment feed is never a show's feed.
        if "comments" in url.lower() or not url.lower().startswith(("http://", "https://")):
            continue
        if url not in found:
            found.append(url)
    return found[:4]


def homepage_feeds(page_url: str) -> list[str]:
    """The feeds the show's own web page names."""
    try:
        reply = net_public.fetch(
            page_url,
            max_bytes=_PAGE_BYTES,
            timeout=_TIMEOUT,
            headers={"User-Agent": http_client.podcast_user_agent()},
        )
    except urllib.error.HTTPError:
        # The page is gone (404, 410...): it names no feed. Only a site that
        # cannot be reached at all is reported as unanswered.
        return []
    if reply.status >= 400:
        return []
    return feed_links(reply.body, reply.final_url or page_url)


def title_search(title: str) -> list[TitleMatch]:
    """Shows with this title on Apple Podcasts and Podcast Index."""
    from quill.core.podcasts import itunes_search, podcast_index

    matches = [
        TitleMatch(feed_url=r.feed_url, title=r.title, source=ITUNES_TITLE)
        for r in itunes_search.search_podcasts(title, limit=5)
    ]
    if podcast_index.available():
        try:
            found = podcast_index.search_podcasts(title, limit=5)
        except podcast_index.PodcastIndexError:
            found = []
        matches += [
            TitleMatch(feed_url=r.feed_url, title=r.title, source=INDEX_TITLE) for r in found
        ]
    return matches


def _episode_starts(url: str) -> bool | None:
    """Whether an episode starts downloading: its first kilobyte, through the
    connection Cast's downloads use -- the reviewed egress site.

    True when it starts; False when the publisher's answer means it is gone (a
    4xx such as 404 or 410, a certificate that no longer checks out, a host
    name that no longer exists); None when it could not tell (a timeout, a
    busy server), which a caller must not read as "gone".
    """
    import socket
    import ssl

    from quill.core.podcasts import feed_auth

    request = urllib.request.Request(
        url, headers={"User-Agent": http_client.podcast_user_agent(), "Range": "bytes=0-1023"}
    )
    try:
        with feed_auth.urlopen_auth_safe(request, timeout=_TIMEOUT, enclosure=True) as response:
            return bool(response.read(1024))
    except urllib.error.HTTPError as error:
        return False if 400 <= error.code < 500 else None
    except urllib.error.URLError as error:
        reason = error.reason
        if isinstance(reason, (ssl.SSLCertVerificationError, socket.gaierror)):
            return False
        return None
    except ssl.SSLCertVerificationError:
        return False
    except Exception:  # noqa: BLE001 - anything else: it could not tell
        return None


def newest_episodes_gone(audio_urls: list[str]) -> bool | None:
    """podcastfix.md item 5: whether a feed's newest two episodes are both gone.

    *audio_urls* newest first. The newest is opened first and, only when it
    does not start, the second, so a healthy feed costs one 1 KB read a day.
    True only when both answer "gone"; False when either starts; None when
    it could not tell.
    """
    answers: list[bool | None] = []
    for url in audio_urls[:_EPISODES_TRIED]:
        answer = _episode_starts(url)
        if answer is True:
            return False
        answers.append(answer)
    if len(answers) == _EPISODES_TRIED and all(a is False for a in answers):
        return True
    return None


def check_feed(feed_url: str) -> CandidateCheck:
    """Read a candidate through Cast's own reader and open its newest episodes."""
    from quill.core.podcasts.feed_reader import FeedReaderError, fetch_and_parse_feed

    try:
        info = fetch_and_parse_feed(feed_url)
    except FeedReaderError as error:
        return CandidateCheck(problem=str(error).split("] ", 1)[-1])
    episodes = [e for e in info.episodes if e.audio_url]
    newest = episodes[0] if episodes else None
    downloads: bool | None = None
    if episodes:
        downloads = any(_episode_starts(e.audio_url) for e in episodes[:_EPISODES_TRIED])
    return CandidateCheck(
        loads=True,
        title=info.title,
        author=str(getattr(info, "author", "") or ""),
        homepage=info.homepage,
        episode_count=len(episodes),
        newest_title=newest.title if newest else "",
        newest_date=newest.published if newest else "",
        episodes_download=downloads,
        audio_urls=tuple(e.audio_url for e in episodes[:20]),
    )


def live_sources() -> Sources:
    """The real network, for the app."""
    return Sources(
        directory_record=directory_record,
        feed_for_guid=feed_for_guid,
        feed_for_itunes_id=feed_for_itunes_id,
        homepage_feeds=homepage_feeds,
        title_search=title_search,
        check_feed=check_feed,
    )
