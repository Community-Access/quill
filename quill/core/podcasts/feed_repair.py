"""Feed Repair: when a podcast's feed dies, find where the show went.

A dead feed is very often a show that **moved**, not one that ended: a network
changes host (Megaphone to Art19, Megaphone to Omny, Libsyn to RSS.com) and
the old address answers "not found" with no redirect left behind. A listener
hears "this feed is gone", and either gives up or searches by hand. The
December 2026 check of a 1,307-feed Downcast library removed 125 dead feeds,
and for 29 of them this module finds the show's new address with no wrong
swap among them (C:\\root\\repair.md has the whole study).

**It suggests; it never switches.** A repair is a set of *findings*: each
candidate address, what vouches for it, and how it checked out. The listener
reads them in Review Feed Repairs and decides. Nothing here changes a
subscription; :mod:`quill.core.podcasts.feed_repair_store` does that, and only
when the listener presses Update.

Where candidates come from, strongest first:

1. **The directory's own record of the old address** (:data:`RECORD`,
   :data:`ITUNES_ID`, :data:`GUID`): Podcast Index looked up *by the old feed
   address*, the Podcasting 2.0 ``podcastGuid`` that record carries, and the
   iTunes ID it carries, looked up on Apple. A directory saying "the show you
   knew at this address now lives at that one" is a statement about *this*
   show, not a guess from its name. In the study every such match whose title
   also agreed was right.
2. **The show's own website** (:data:`HOMEPAGE`): the
   ``<link rel="alternate" type="application/rss+xml">`` tags on the page the
   feed named as its home. Excellent when the title agrees; dangerous when it
   does not, because the same page also advertises the blog's feed.
3. **A title search** (:data:`ITUNES_TITLE`, :data:`INDEX_TITLE`): never
   enough on its own. "The Daily Podcast" matched the New York Times' *The
   Daily*; "Saints" a sports show. Only with the same website behind it.

Every candidate is read through Cast's own feed reader and its newest episodes
are opened, because two of the study's "candidates" were the same dead show at
another address. The rule that turns all of that into a confidence is
:func:`confidence`, and it is pure, so the study's real cases are its tests.

wx-free, strict-typed. The network lives behind :class:`Sources`, so the whole
search runs in a test without a socket.
"""

from __future__ import annotations

import re
import urllib.parse
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from difflib import SequenceMatcher

from quill.core.display_text import decode_entities

__all__ = [
    "GUID",
    "HOMEPAGE",
    "INDEX_TITLE",
    "ITUNES_ID",
    "ITUNES_TITLE",
    "LISTENER",
    "POSSIBLE",
    "RECORD",
    "RECORD_SOURCES",
    "SUGGESTED",
    "Candidate",
    "CandidateCheck",
    "DirectoryRecord",
    "OldShow",
    "RepairFindings",
    "Sources",
    "TitleMatch",
    "confidence",
    "find_repair",
    "rank",
    "same_address",
    "same_website",
    "title_similarity",
]

#: Where a candidate came from. Stored in saved findings: never rename one.
RECORD = "index-record"
ITUNES_ID = "itunes-id"
GUID = "podcast-guid"
HOMEPAGE = "homepage"
ITUNES_TITLE = "itunes-title"
INDEX_TITLE = "index-title"
#: An address the listener typed in Review Feed Repairs (Enter Address).
LISTENER = "listener"

#: Sources that are a directory's statement about the old address itself.
RECORD_SOURCES: frozenset[str] = frozenset({RECORD, ITUNES_ID, GUID})

#: Confidence, stored in saved findings.
SUGGESTED = "suggested"
POSSIBLE = "possible"

#: Title agreement needed beside a directory record (Alex Jones Show became
#: "Alex Jones Show - AlexJones.media" and was right, at 0.61: below this it is
#: only a Possible match, never pre-chosen).
_RECORD_TITLE = 0.8
#: Title agreement needed beside the same website, with no directory record.
_SITE_TITLE = 0.9
#: The most candidates one repair checks over the network.
MAX_CANDIDATES = 8

_FILLER = re.compile(r"\b(the|podcast|a|an|show|audio|series|with)\b")


def _norm(text: str) -> str:
    text = decode_entities(text or "").lower()
    text = _FILLER.sub(" ", text)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def title_similarity(a: str, b: str) -> float:
    """How alike two show titles are, 0 to 1, ignoring case, punctuation and
    the words every podcast title has ("the", "podcast", "show")."""
    left, right = _norm(a), _norm(b)
    if not left or not right:
        return 0.0
    return round(SequenceMatcher(None, left, right).ratio(), 2)


def _host(url: str) -> str:
    host = (urllib.parse.urlsplit(url or "").hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def same_website(a: str, b: str) -> bool:
    """Whether two web pages are on the same site (``www.`` ignored)."""
    left, right = _host(a), _host(b)
    return bool(left) and left == right


def same_address(a: str, b: str) -> bool:
    """Whether two feed addresses are the same feed: scheme, ``www.``, case of
    the host and a trailing slash do not make a feed a different one."""

    def key(url: str) -> str:
        parts = urllib.parse.urlsplit((url or "").strip())
        path = parts.path.rstrip("/") or "/"
        return f"{_host(url)}{path}?{parts.query}"

    return key(a) == key(b)


@dataclass(frozen=True, slots=True)
class OldShow:
    """What Cast knew about the show whose feed died."""

    feed_url: str
    title: str
    homepage: str = ""
    author: str = ""
    episode_count: int = 0
    #: The newest episode Cast has, as the feed dated it (ISO), and its title.
    newest_date: str = ""
    newest_title: str = ""
    #: Audio addresses of the episodes Cast has, to spot the same dead show at
    #: a new address.
    audio_urls: tuple[str, ...] = ()
    #: A feed with a username: its address may carry a token, so it is never
    #: sent to a directory.
    private: bool = False


@dataclass(frozen=True, slots=True)
class CandidateCheck:
    """How a candidate address checked out through Cast's own reader."""

    loads: bool = False
    title: str = ""
    author: str = ""
    homepage: str = ""
    episode_count: int = 0
    newest_title: str = ""
    newest_date: str = ""
    #: True when one of the newest episodes started downloading; None when
    #: the feed has no episodes to try.
    episodes_download: bool | None = None
    #: The plain sentence for why it did not load, when it did not.
    problem: str = ""
    audio_urls: tuple[str, ...] = ()

    @property
    def works(self) -> bool:
        return self.loads and self.episode_count > 0 and self.episodes_download is True

    def to_dict(self) -> dict[str, object]:
        return {
            "loads": self.loads,
            "title": self.title,
            "author": self.author,
            "homepage": self.homepage,
            "episode_count": self.episode_count,
            "newest_title": self.newest_title,
            "newest_date": self.newest_date,
            "episodes_download": self.episodes_download,
            "problem": self.problem,
        }

    @classmethod
    def from_dict(cls, raw: object) -> CandidateCheck:
        data = raw if isinstance(raw, dict) else {}
        downloads = data.get("episodes_download")
        return cls(
            loads=bool(data.get("loads")),
            title=str(data.get("title") or ""),
            author=str(data.get("author") or ""),
            homepage=str(data.get("homepage") or ""),
            episode_count=_int(data.get("episode_count")),
            newest_title=str(data.get("newest_title") or ""),
            newest_date=str(data.get("newest_date") or ""),
            episodes_download=downloads if isinstance(downloads, bool) else None,
            problem=str(data.get("problem") or ""),
        )


def _int(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        return 0
    try:
        return max(0, int(float(value)))
    except (TypeError, ValueError):
        return 0


@dataclass(frozen=True, slots=True)
class Candidate:
    """One address the show might now live at, with everything that vouches
    for it and how it checked out."""

    feed_url: str
    sources: tuple[str, ...] = ()
    check: CandidateCheck = field(default_factory=CandidateCheck)
    #: Title agreement with the old show, 0 to 1.
    title_match: float = 0.0
    #: The candidate names the same website as the old feed did.
    website_match: bool = False
    #: The same dead episodes at another address (the old show's audio).
    same_dead_show: bool = False
    #: :data:`SUGGESTED`, :data:`POSSIBLE` or "" (not offered).
    confidence: str = ""

    @property
    def from_record(self) -> bool:
        return bool(set(self.sources) & RECORD_SOURCES)

    def to_dict(self) -> dict[str, object]:
        return {
            "feed_url": self.feed_url,
            "sources": list(self.sources),
            "check": self.check.to_dict(),
            "title_match": self.title_match,
            "website_match": self.website_match,
            "same_dead_show": self.same_dead_show,
            "confidence": self.confidence,
        }

    @classmethod
    def from_dict(cls, raw: object) -> Candidate | None:
        data = raw if isinstance(raw, dict) else {}
        url = str(data.get("feed_url") or "")
        if not url:
            return None
        sources = data.get("sources")
        try:
            match = float(data.get("title_match") or 0.0)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            match = 0.0
        return cls(
            feed_url=url,
            sources=tuple(str(s) for s in sources) if isinstance(sources, list) else (),
            check=CandidateCheck.from_dict(data.get("check")),
            title_match=match,
            website_match=bool(data.get("website_match")),
            same_dead_show=bool(data.get("same_dead_show")),
            confidence=str(data.get("confidence") or ""),
        )


def confidence(candidate: Candidate) -> str:
    """The study's rule: :data:`SUGGESTED`, :data:`POSSIBLE` or "".

    A candidate is offered only when it works -- it loads, has episodes, and
    one of its newest episodes starts downloading -- and is not the same dead
    show at another address. Then:

    * **Suggested**: a directory record ties the old address to it and the
      titles agree (0.8 or better); or the titles agree closely (0.9) and it
      names the same website the old feed did.
    * **Possible match**: a directory record ties it to the old address but the
      title changed; or the same website with a title that is close (0.8) but
      not close enough.
    * A title match with nothing else is never offered.
    """
    if not candidate.check.works or candidate.same_dead_show:
        return ""
    if LISTENER in candidate.sources:
        return SUGGESTED
    match = candidate.title_match
    if candidate.from_record and match >= _RECORD_TITLE:
        return SUGGESTED
    if candidate.website_match and match >= _SITE_TITLE:
        return SUGGESTED
    if candidate.from_record:
        return POSSIBLE
    if candidate.website_match and match >= _RECORD_TITLE:
        return POSSIBLE
    return ""


def rank(candidates: Sequence[Candidate]) -> list[Candidate]:
    """Offered candidates only, best first: Suggested before Possible, then a
    directory record before a website, then the bigger and the more recent
    feed (the study's Penny Forward and Braillecast had several working feeds
    on one site, and the show's whole archive is the one to keep)."""
    offered = [c for c in candidates if c.confidence]

    def key(c: Candidate) -> tuple[int, int, int, int, str]:
        return (
            0 if c.confidence == SUGGESTED else 1,
            0 if LISTENER in c.sources else 1,
            0 if c.from_record else 1,
            -c.check.episode_count,
            "",
        )

    return sorted(offered, key=key)


@dataclass(frozen=True, slots=True)
class DirectoryRecord:
    """What Podcast Index says about the old address."""

    feed_url: str = ""
    title: str = ""
    author: str = ""
    homepage: str = ""
    itunes_id: str = ""
    podcast_guid: str = ""


@dataclass(frozen=True, slots=True)
class TitleMatch:
    """A directory search result for the show's title."""

    feed_url: str
    title: str
    source: str


@dataclass(frozen=True, slots=True)
class Sources:
    """The network, behind six questions, so a test can answer them."""

    directory_record: Callable[[str], DirectoryRecord | None]
    feed_for_guid: Callable[[str], str]
    feed_for_itunes_id: Callable[[str], str]
    homepage_feeds: Callable[[str], list[str]]
    title_search: Callable[[str], list[TitleMatch]]
    check_feed: Callable[[str], CandidateCheck]


@dataclass(slots=True)
class RepairFindings:
    """Everything one repair search found, saved with the repair so the
    findings report still says what Cast saw when it is read a week later."""

    old: OldShow
    #: The failure that started it: a ``feed_problems`` kind and its sentence.
    failure_kind: str = ""
    failure_sentence: str = ""
    failure_run: int = 0
    failing_since: str = ""
    searched_at: str = ""
    #: Offered candidates, best first (:func:`rank`).
    candidates: list[Candidate] = field(default_factory=list)
    #: What the directory record said, when there was one.
    record: DirectoryRecord | None = None
    #: Sources that could not be asked, in plain words ("Podcast Index did not
    #: answer"), so "nothing found" is never confused with "nobody asked".
    unanswered: list[str] = field(default_factory=list)
    #: The candidate the listener chose with Choose Another ("" = the first).
    chosen_url: str = ""

    @property
    def best(self) -> Candidate | None:
        if self.chosen_url:
            for candidate in self.candidates:
                if candidate.feed_url == self.chosen_url:
                    return candidate
        return self.candidates[0] if self.candidates else None

    @property
    def status(self) -> str:
        """:data:`SUGGESTED`, :data:`POSSIBLE` or "not_found"."""
        best = self.best
        return best.confidence if best is not None else "not_found"

    def to_dict(self) -> dict[str, object]:
        old = self.old
        record = self.record
        return {
            "old": {
                "feed_url": old.feed_url,
                "title": old.title,
                "homepage": old.homepage,
                "author": old.author,
                "episode_count": old.episode_count,
                "newest_date": old.newest_date,
                "newest_title": old.newest_title,
                "private": old.private,
            },
            "failure_kind": self.failure_kind,
            "failure_sentence": self.failure_sentence,
            "failure_run": self.failure_run,
            "failing_since": self.failing_since,
            "searched_at": self.searched_at,
            "candidates": [c.to_dict() for c in self.candidates],
            "record": (
                {
                    "feed_url": record.feed_url,
                    "title": record.title,
                    "author": record.author,
                    "homepage": record.homepage,
                    "itunes_id": record.itunes_id,
                    "podcast_guid": record.podcast_guid,
                }
                if record is not None
                else None
            ),
            "unanswered": list(self.unanswered),
            "chosen_url": self.chosen_url,
        }

    @classmethod
    def from_dict(cls, raw: object) -> RepairFindings | None:
        data = raw if isinstance(raw, dict) else {}
        old_raw = data.get("old")
        if not isinstance(old_raw, dict) or not old_raw.get("feed_url"):
            return None
        old = OldShow(
            feed_url=str(old_raw.get("feed_url") or ""),
            title=str(old_raw.get("title") or ""),
            homepage=str(old_raw.get("homepage") or ""),
            author=str(old_raw.get("author") or ""),
            episode_count=_int(old_raw.get("episode_count")),
            newest_date=str(old_raw.get("newest_date") or ""),
            newest_title=str(old_raw.get("newest_title") or ""),
            private=bool(old_raw.get("private")),
        )
        rec_raw = data.get("record")
        record = (
            DirectoryRecord(**{k: str(rec_raw.get(k) or "") for k in DirectoryRecord.__slots__})  # type: ignore[arg-type]
            if isinstance(rec_raw, dict)
            else None
        )
        cands = data.get("candidates")
        candidates = [
            c
            for c in (Candidate.from_dict(x) for x in (cands if isinstance(cands, list) else []))
            if c
        ]
        unanswered = data.get("unanswered")
        return cls(
            old=old,
            failure_kind=str(data.get("failure_kind") or ""),
            failure_sentence=str(data.get("failure_sentence") or ""),
            failure_run=_int(data.get("failure_run")),
            failing_since=str(data.get("failing_since") or ""),
            searched_at=str(data.get("searched_at") or ""),
            candidates=candidates,
            record=record,
            unanswered=[str(u) for u in unanswered] if isinstance(unanswered, list) else [],
            chosen_url=str(data.get("chosen_url") or ""),
        )


def _assess(old: OldShow, url: str, sources: tuple[str, ...], check: CandidateCheck) -> Candidate:
    dead = bool(old.audio_urls) and bool(check.audio_urls) and not check.episodes_download
    if not dead and old.audio_urls and check.audio_urls and check.episodes_download is not True:
        dead = bool(set(old.audio_urls) & set(check.audio_urls))
    candidate = Candidate(
        feed_url=url,
        sources=sources,
        check=check,
        title_match=title_similarity(check.title, old.title) if check.loads else 0.0,
        website_match=bool(old.homepage) and same_website(check.homepage, old.homepage),
        same_dead_show=dead,
    )
    return replace(candidate, confidence=confidence(candidate))


def find_repair(
    old: OldShow,
    sources: Sources,
    *,
    failure_kind: str = "",
    failure_sentence: str = "",
    failure_run: int = 0,
    failing_since: str = "",
    extra_urls: Sequence[str] = (),
    now: datetime | None = None,
) -> RepairFindings:
    """Search every source for where *old* went, check each candidate, and
    return the findings. Never raises for a source that fails: it is named
    in ``unanswered`` and the search goes on.

    *extra_urls* are addresses the listener typed (Enter Address): checked the
    same way, marked :data:`LISTENER`, and offered first when they work.
    """
    if "&" in old.title:
        # A title that arrived HTML-escaped ("Winnie Taylor&apos;s") is matched,
        # and spoken, as the words it stands for.
        old = replace(old, title=decode_entities(old.title))
    found: dict[str, list[str]] = {}
    unanswered: list[str] = []

    def add(url: str, source: str) -> None:
        url = (url or "").strip()
        if not url or same_address(url, old.feed_url):
            return
        for known in found:
            if same_address(known, url):
                if source not in found[known]:
                    found[known].append(source)
                return
        found[url] = [source]

    for url in extra_urls:
        add(url, LISTENER)
    record: DirectoryRecord | None = None
    # A private feed's address may carry a token: never sent to a directory.
    if not old.private:
        try:
            record = sources.directory_record(old.feed_url)
        except Exception:  # noqa: BLE001 - a source that fails is named, not fatal
            unanswered.append("Podcast Index could not be reached.")
        if record is not None:
            add(record.feed_url, RECORD)
            for ask, value, source, name in (
                (sources.feed_for_guid, record.podcast_guid, GUID, "Podcast Index"),
                (sources.feed_for_itunes_id, record.itunes_id, ITUNES_ID, "Apple Podcasts"),
            ):
                if not value:
                    continue
                try:
                    add(ask(value), source)
                except Exception:  # noqa: BLE001
                    unanswered.append(f"{name} could not be reached.")
    homepage = old.homepage or (record.homepage if record else "")
    if homepage:
        try:
            for url in sources.homepage_feeds(homepage):
                add(url, HOMEPAGE)
        except Exception:  # noqa: BLE001
            unanswered.append("The show's website could not be reached.")
    if old.title and not old.private:
        try:
            for match in sources.title_search(old.title):
                # Only near-identical titles are worth checking at all; the
                # rule still needs a second witness before offering one.
                if title_similarity(match.title, old.title) >= _RECORD_TITLE:
                    add(match.feed_url, match.source)
        except Exception:  # noqa: BLE001
            unanswered.append("The podcast directories could not be searched.")

    def priority(item: tuple[str, list[str]]) -> int:
        srcs = set(item[1])
        if LISTENER in srcs:
            return 0
        if srcs & RECORD_SOURCES:
            return 1
        if HOMEPAGE in srcs:
            return 2
        return 3

    checked: list[Candidate] = []
    for url, srcs in sorted(found.items(), key=priority)[:MAX_CANDIDATES]:
        try:
            check = sources.check_feed(url)
        except Exception as error:  # noqa: BLE001
            check = CandidateCheck(problem=str(error) or "It could not be read.")
        checked.append(_assess(old, url, tuple(srcs), check))
    return RepairFindings(
        old=old,
        failure_kind=failure_kind,
        failure_sentence=failure_sentence,
        failure_run=failure_run,
        failing_since=failing_since,
        searched_at=(now or datetime.now(UTC)).isoformat(),
        candidates=rank(checked),
        record=record,
        unanswered=unanswered,
    )
