"""Feed Repair's bookkeeping on the library: what is in review, what was
decided, and how to switch (and switch back) a show's address.

One small dict per podcast in ``PodcastLibrary.feed_repairs``, like
``show_check_state``. It holds:

* ``findings`` -- the saved :class:`~quill.core.podcasts.feed_repair.RepairFindings`
  while the show is **in review**;
* ``failing_since`` -- when the feed first failed a permanent way, so the
  refresh trigger can wait a week before searching;
* ``searched_at`` -- the last search, so a show that has really ended does not
  ask the directories more than once a month;
* ``remind_after`` / ``kept_until`` / ``never`` -- Remind Me Later, Keep Old
  Address and "don't suggest again";
* ``history`` -- every address change a repair made, with what is needed to
  undo it.

**In review means not refreshed** (:func:`skip_refresh`): the feed has failed a
permanent way several times, so reading it again only spends time the live
feeds are waiting for. Check Again, or refreshing that one show by hand, still
reads it.

wx-free, strict-typed, pure apart from the clock.
"""

from __future__ import annotations

import os
import urllib.parse
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from quill.core.podcasts import feed_problems
from quill.core.podcasts.feed_repair import OldShow, RepairFindings
from quill.core.podcasts.feed_repair_report import HistoryMatch
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.models_episode import PodcastEpisode
from quill.core.podcasts.subscriptions import PodcastLibrary

__all__ = [
    "AppliedRepair",
    "apply_repair",
    "clear",
    "findings_for",
    "history_match",
    "in_review",
    "keep_old_address",
    "needs_episode_search",
    "needs_search",
    "note_failure",
    "note_searched",
    "note_success",
    "old_show",
    "put_in_review",
    "remind_later",
    "review_line",
    "reviews",
    "skip_refresh",
    "undo_last_repair",
]

#: The refresh trigger: a permanent failure this many checks in a row ...
FAILURES_BEFORE_SEARCH = 3
#: ... lasting at least this long ...
DAYS_BEFORE_SEARCH = 7
#: ... and no search for this show in this long.
DAYS_BETWEEN_SEARCHES = 30
#: Remind Me Later and Keep Old Address.
REMIND_DAYS = 7
KEEP_DAYS = 30
#: A feed whose episodes are gone (podcastfix.md item 5) is searched for once
#: a second daily check, this long after the first, finds them still gone: one
#: bad hour at a publisher's file host is not a show that has moved.
DAYS_EPISODES_GONE = 1
#: The failure kind and sentence a search for that case starts from.
EPISODES_GONE = "episodes_gone"
EPISODES_GONE_SENTENCE = "The feed loads, but its newest episodes no longer download."

_FINDINGS = "findings"
_SINCE = "failing_since"
_SEARCHED = "searched_at"
_REMIND = "remind_after"
_KEPT = "kept_until"
_NEVER = "never"
_HISTORY = "history"


def _now(now: datetime | None) -> datetime:
    return now or datetime.now(UTC)


def _stamp(value: object) -> datetime | None:
    try:
        moment = datetime.fromisoformat(str(value or ""))
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _read(library: PodcastLibrary, show_id: str) -> dict[str, object]:
    return library.feed_repairs.get(show_id) or {}


def _write(library: PodcastLibrary, show_id: str) -> dict[str, object]:
    return library.feed_repairs.setdefault(show_id, {})


def _tidy(library: PodcastLibrary, show_id: str) -> None:
    if not library.feed_repairs.get(show_id):
        library.feed_repairs.pop(show_id, None)


# -- review ------------------------------------------------------------------


def findings_for(library: PodcastLibrary, show: PodcastShow) -> RepairFindings | None:
    """The saved findings while *show* is in review, else None."""
    return RepairFindings.from_dict(_read(library, show.id).get(_FINDINGS))


def in_review(library: PodcastLibrary, show: PodcastShow, *, now: datetime | None = None) -> bool:
    """Whether *show* is listed in Needs Review now (Remind Me Later hides it
    until its date)."""
    state = _read(library, show.id)
    if not state.get(_FINDINGS):
        return False
    remind = _stamp(state.get(_REMIND))
    return remind is None or _now(now) >= remind


def skip_refresh(library: PodcastLibrary, show: PodcastShow) -> bool:
    """Whether the refresh of many shows passes *show* by: it is in review,
    listed or reminded-later alike. One show refreshed by hand is never
    skipped -- the caller decides that, not this."""
    return bool(_read(library, show.id).get(_FINDINGS))


def reviews(
    library: PodcastLibrary, *, now: datetime | None = None
) -> list[tuple[PodcastShow, RepairFindings]]:
    """Every listed show in review with its findings: Suggested first, then
    Possible match, then not found; by title within each."""
    order = {"suggested": 0, "possible": 1}
    rows: list[tuple[PodcastShow, RepairFindings]] = []
    for show in library.shows:
        if in_review(library, show, now=now):
            findings = findings_for(library, show)
            if findings is not None:
                rows.append((show, findings))
    rows.sort(key=lambda r: (order.get(r[1].status, 2), r[0].title.casefold()))
    return rows


def review_line(library: PodcastLibrary, *, now: datetime | None = None) -> str:
    """The line a refresh summary gains while shows wait in Needs Review, or "".

    "7 feeds have moved; they are in Needs Review." (repair.md). Shows for
    which nothing was found are named apart, because "moved" would be untrue.
    """
    rows = reviews(library, now=now)
    moved = sum(1 for _show, findings in rows if findings.best is not None)
    lost = len(rows) - moved
    parts: list[str] = []
    if moved:
        parts.append(
            "1 feed has moved; it is in Needs Review."
            if moved == 1
            else f"{moved} feeds have moved; they are in Needs Review."
        )
    if lost:
        parts.append(
            "1 feed stopped working and no new address was found; it is in Needs Review."
            if lost == 1
            else f"{lost} feeds stopped working and no new address was found; "
            "they are in Needs Review."
        )
    return " ".join(parts)


def note_searched(library: PodcastLibrary, show: PodcastShow, findings: RepairFindings) -> None:
    """Remember that a search ran, without listing the show: a search that
    found nothing for a feed that still loads, or one asked for by hand."""
    _write(library, show.id)[_SEARCHED] = findings.searched_at


def put_in_review(
    library: PodcastLibrary,
    show: PodcastShow,
    findings: RepairFindings,
    *,
    deliberate: bool = False,
) -> bool:
    """Save a search's findings. Returns whether the show is now listed: a show
    whose listener said "don't suggest again", or kept its address within the
    month, records the search but is not listed -- unless *deliberate*: the
    listener asked for this search (Find New Address), which is its own answer.
    """
    state = _write(library, show.id)
    state[_SEARCHED] = findings.searched_at
    if deliberate:
        state.pop(_NEVER, None)
        state.pop(_KEPT, None)
    if state.get(_NEVER):
        return False
    kept = _stamp(state.get(_KEPT))
    searched = _stamp(findings.searched_at) or datetime.now(UTC)
    if kept is not None and searched < kept:
        return False
    state[_FINDINGS] = findings.to_dict()
    state.pop(_REMIND, None)
    return True


def choose(library: PodcastLibrary, show: PodcastShow, feed_url: str) -> None:
    """Choose Another: make *feed_url* the suggestion."""
    findings = findings_for(library, show)
    if findings is None:
        return
    findings.chosen_url = feed_url
    _write(library, show.id)[_FINDINGS] = findings.to_dict()


def remind_later(
    library: PodcastLibrary, show: PodcastShow, *, now: datetime | None = None
) -> None:
    """Remind Me Later: off the list for a week, still not refreshed."""
    _write(library, show.id)[_REMIND] = (_now(now) + timedelta(days=REMIND_DAYS)).isoformat()


def keep_old_address(
    library: PodcastLibrary, show: PodcastShow, *, never: bool = False, now: datetime | None = None
) -> None:
    """Keep Old Address: out of review and refreshed again at once; not
    suggested for a month, or ever with *never*."""
    state = _write(library, show.id)
    state.pop(_FINDINGS, None)
    state.pop(_REMIND, None)
    state.pop(_SINCE, None)
    state[_KEPT] = (_now(now) + timedelta(days=KEEP_DAYS)).isoformat()
    if never:
        state[_NEVER] = True


def clear(library: PodcastLibrary, show_id: str) -> None:
    """Forget everything about a show (it was removed)."""
    library.feed_repairs.pop(show_id, None)


# -- the refresh trigger -------------------------------------------------------


def note_failure(
    library: PodcastLibrary, show: PodcastShow, kind: str, *, now: datetime | None = None
) -> None:
    """A refresh failed. Remember when a *permanent* failure began; a
    temporary one (a timeout, a server error) starts nothing."""
    if kind not in feed_problems.WORTH_A_SEARCH:
        return
    state = _write(library, show.id)
    state.setdefault(_SINCE, _now(now).isoformat())


def note_success(library: PodcastLibrary, show: PodcastShow) -> None:
    """A refresh read the feed: any failure run is over."""
    state = library.feed_repairs.get(show.id)
    if state and _SINCE in state:
        state.pop(_SINCE, None)
        _tidy(library, show.id)


def needs_search(
    library: PodcastLibrary,
    show: PodcastShow,
    *,
    kind: str,
    failure_run: int,
    now: datetime | None = None,
) -> bool:
    """Whether a refresh should quietly look for *show*'s new address now: a
    permanent failure, three checks in a row and a week long, not searched in
    the last month, and not already in review or dismissed for good."""
    if show.is_local or kind not in feed_problems.WORTH_A_SEARCH:
        return False
    if failure_run < FAILURES_BEFORE_SEARCH:
        return False
    state = _read(library, show.id)
    current = _now(now)
    since = _stamp(state.get(_SINCE))
    if since is None or current - since < timedelta(days=DAYS_BEFORE_SEARCH):
        return False
    return _may_search(state, current)


def needs_episode_search(
    library: PodcastLibrary,
    show: PodcastShow,
    gone_since: datetime | None,
    *,
    now: datetime | None = None,
) -> bool:
    """Whether a feed that loads while its episodes are gone (podcastfix.md
    item 5) should be searched for now: still gone a day after it was first
    found gone, and the same monthly limit and dismissals as any search."""
    if show.is_local or gone_since is None:
        return False
    current = _now(now)
    if current - gone_since < timedelta(days=DAYS_EPISODES_GONE):
        return False
    return _may_search(_read(library, show.id), current)


def _may_search(state: dict[str, object], current: datetime) -> bool:
    """Not in review, not dismissed, and not searched within the month."""
    if state.get(_FINDINGS) or state.get(_NEVER):
        return False
    kept = _stamp(state.get(_KEPT))
    if kept is not None and current < kept:
        return False
    searched = _stamp(state.get(_SEARCHED))
    return searched is None or current - searched >= timedelta(days=DAYS_BETWEEN_SEARCHES)


def failing_since(library: PodcastLibrary, show: PodcastShow) -> str:
    return str(_read(library, show.id).get(_SINCE) or "")


# -- what Cast knew -------------------------------------------------------------


def old_show(show: PodcastShow) -> OldShow:
    """The facts a repair search starts from."""
    from quill.core.podcasts.check_state import newest_episode_date

    newest = newest_episode_date(show)
    newest_title = ""
    if newest is not None:
        from quill.core.podcasts.row_speech import _parse  # noqa: PLC2701 - one parser

        for episode in show.episodes:
            if _parse(episode.published) == newest:
                newest_title = episode.title
                break
    return OldShow(
        feed_url=show.feed_url,
        title=show.feed_title or show.title,
        homepage=show.homepage,
        author="",
        episode_count=len(show.episodes),
        newest_date=newest.isoformat() if newest else "",
        newest_title=newest_title,
        audio_urls=tuple(e.audio_url for e in show.episodes[:50] if e.audio_url),
        private=bool(show.feed_username),
    )


# -- history and the switch -------------------------------------------------------


def _host(url: str) -> str:
    return (urllib.parse.urlsplit(url or "").hostname or "").lower()


def _file_key(url: str) -> str:
    """An episode's audio file name, which survives most host moves even when
    the measurement prefixes in front of it change."""
    path = urllib.parse.urlsplit(url or "").path
    return os.path.basename(path).lower()


def _title_key(episode: PodcastEpisode) -> str:
    return " ".join(episode.title.casefold().split()) + "|" + (episode.published or "")[:16]


def _pairs(
    old: list[PodcastEpisode], new: list[PodcastEpisode]
) -> list[tuple[PodcastEpisode, PodcastEpisode]]:
    """Old episode -> new episode, by GUID, then audio file name, then title
    and date. Each new episode is used once."""
    by_guid = {e.guid: e for e in new if e.guid}
    by_file: dict[str, PodcastEpisode] = {}
    for e in new:
        key = _file_key(e.audio_url)
        if key and key not in by_file:
            by_file[key] = e
    by_title = {_title_key(e): e for e in new}
    used: set[int] = set()
    pairs: list[tuple[PodcastEpisode, PodcastEpisode]] = []
    for episode in old:
        match = by_guid.get(episode.guid)
        if match is None:
            key = _file_key(episode.audio_url)
            match = by_file.get(key) if key else None
        if match is None:
            match = by_title.get(_title_key(episode))
        if match is not None and id(match) not in used:
            used.add(id(match))
            pairs.append((episode, match))
    return pairs


def history_match(show: PodcastShow, new_episodes: list[PodcastEpisode]) -> HistoryMatch:
    """How much of *show*'s history the new feed would carry over."""
    pairs = _pairs(show.episodes, new_episodes)
    matched = [old for old, _new in pairs]
    return HistoryMatch(
        total=len(show.episodes),
        matched=len(matched),
        played=sum(1 for e in matched if e.played),
        downloaded=sum(1 for e in matched if e.downloaded_path),
        in_progress=sum(1 for e in matched if e.position_ms and not e.played),
    )


@dataclass(frozen=True, slots=True)
class AppliedRepair:
    old_url: str
    new_url: str
    matched: int


def apply_repair(
    library: PodcastLibrary,
    show: PodcastShow,
    new_url: str,
    new_episodes: list[PodcastEpisode],
    *,
    now: datetime | None = None,
) -> AppliedRepair:
    """Update to New Address: switch the subscription and carry the history.

    Every matched episode takes the new feed's GUID and audio address, so the
    next refresh merges the new feed into it -- played, downloaded and resume
    states intact -- instead of adding a second copy beside it. What changed is
    kept in the show's history, so :func:`undo_last_repair` can put it back.
    """
    pairs = _pairs(show.episodes, new_episodes)
    changes = [
        {"old_guid": old.guid, "old_audio": old.audio_url, "new_guid": new.guid or old.guid}
        for old, new in pairs
        if old.guid != new.guid or old.audio_url != new.audio_url
    ]
    for old, new in pairs:
        if new.guid:
            old.guid = new.guid
        if new.audio_url:
            old.audio_url = new.audio_url
    old_url = show.feed_url
    show.feed_url = new_url
    # A saved sign-in is never carried to a new host: the next read of the new
    # address would otherwise send it there (feed_auth matches the stored
    # address's host). Undo gives it back with the old address.
    username = show.feed_username
    if username and _host(old_url) != _host(new_url):
        show.feed_username = ""
    else:
        username = ""
    state = _write(library, show.id)
    history = state.get(_HISTORY)
    entries = list(history) if isinstance(history, list) else []
    entries.append({
        "from": old_url,
        "to": new_url,
        "at": _now(now).isoformat(),
        "episodes": changes,
        **({"username": username} if username else {}),
    })
    state[_HISTORY] = entries[-10:]
    for key in (_FINDINGS, _REMIND, _SINCE, _KEPT):
        state.pop(key, None)
    library.show_check_state.pop(show.id, None)
    return AppliedRepair(old_url=old_url, new_url=new_url, matched=len(pairs))


def last_repair(library: PodcastLibrary, show: PodcastShow) -> dict[str, object] | None:
    history = _read(library, show.id).get(_HISTORY)
    if isinstance(history, list) and history and isinstance(history[-1], dict):
        return history[-1]
    return None


def can_undo(library: PodcastLibrary, show: PodcastShow) -> bool:
    """Whether Undo Last Update has something to put back."""
    entry = last_repair(library, show)
    return entry is not None and show.feed_url == entry.get("to")


def undo_last_repair(library: PodcastLibrary, show: PodcastShow) -> bool:
    """Put the address and the episodes back as they were before the last
    repair. Returns whether there was one to undo."""
    entry = last_repair(library, show)
    if entry is None or show.feed_url != entry.get("to"):
        return False
    by_guid = {e.guid: e for e in show.episodes}
    changes = entry.get("episodes")
    for change in changes if isinstance(changes, list) else []:
        if not isinstance(change, dict):
            continue
        key = str(change.get("new_guid") or change.get("old_guid") or "")
        episode = by_guid.get(key)
        if episode is not None:
            episode.guid = str(change.get("old_guid") or episode.guid)
            episode.audio_url = str(change.get("old_audio") or episode.audio_url)
    show.feed_url = str(entry.get("from") or show.feed_url)
    if entry.get("username") and not show.feed_username:
        show.feed_username = str(entry["username"])
    history = _read(library, show.id).get(_HISTORY)
    if isinstance(history, list):
        history.pop()
    library.show_check_state.pop(show.id, None)
    return True
