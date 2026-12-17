"""The findings report for one Feed Repair: what Cast found, and why it thinks so.

The listener decides every repair, so they get the evidence and not a verdict.
The report answers seven questions in a fixed order, each under its own
heading so a screen reader can jump from one to the next and read only what
it needs:

1. What happened to the old feed.
2. What Cast found, and how sure it is.
3. The evidence, one line per witness (and the witnesses that disagreed).
4. Old and new, side by side: where a wrong swap shows itself.
5. Your listening history: what carries over on Update.
6. Things to know before you update: only the warnings that apply.
7. Other candidates, each with its own evidence.

Every sentence is built from facts Cast gathered; nothing is generated. The
first line is the one-sentence summary the review list shows, so the list and
the report can never disagree. Pure: findings in, text out.
"""

from __future__ import annotations

import urllib.parse
from dataclasses import dataclass
from datetime import UTC, datetime

from quill.core.podcasts.feed_repair import (
    GUID,
    HOMEPAGE,
    INDEX_TITLE,
    ITUNES_ID,
    ITUNES_TITLE,
    LISTENER,
    POSSIBLE,
    RECORD,
    SUGGESTED,
    Candidate,
    RepairFindings,
)

__all__ = ["HistoryMatch", "evidence_lines", "report", "summary"]

#: A show with no new episode for this long "may have ended".
_ENDED_DAYS = 365


@dataclass(frozen=True, slots=True)
class HistoryMatch:
    """How much of the listener's own history the new feed would carry."""

    total: int = 0
    matched: int = 0
    played: int = 0
    downloaded: int = 0
    in_progress: int = 0


def _site(url: str) -> str:
    host = (urllib.parse.urlsplit(url or "").hostname or "").lower()
    return host[4:] if host.startswith("www.") else host


def _parse(value: str) -> datetime | None:
    from email.utils import parsedate_to_datetime

    text = (value or "").strip()
    if not text:
        return None
    try:
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        try:
            moment = parsedate_to_datetime(text)
        except (TypeError, ValueError, IndexError):
            return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def _day(value: str) -> str:
    moment = _parse(value)
    return f"{moment.day} {moment:%B %Y}" if moment else ""


def _count(n: int, word: str) -> str:
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def summary(findings: RepairFindings) -> str:
    """The one sentence the review list shows for this show."""
    title = findings.old.title or "This podcast"
    best = findings.best
    if best is None:
        return f"{title}: no new address found. The show may have ended."
    check = best.check
    where = _site(best.feed_url) or best.feed_url
    sure = "Suggested" if best.confidence == SUGGESTED else "Possible match"
    newest = _day(check.newest_date)
    tail = f", newest {newest}" if newest else ""
    return f"{title}: moved to {where}. {sure}. {_count(check.episode_count, 'episode')}{tail}."


def evidence_lines(candidate: Candidate, findings: RepairFindings) -> list[str]:
    """One plain sentence per witness for *candidate*, then what disagreed."""
    old = findings.old
    sources = set(candidate.sources)
    lines: list[str] = []
    if LISTENER in sources:
        lines.append("You entered this address.")
    if RECORD in sources:
        lines.append("Podcast Index's record for your old address points here.")
    if GUID in sources:
        lines.append(
            "The show's permanent podcast ID (its Podcasting 2.0 GUID) belongs to this feed."
        )
    if ITUNES_ID in sources:
        lines.append("Apple Podcasts lists this show, by its ID, at this address.")
    if HOMEPAGE in sources:
        site = _site(old.homepage) or "The show's website"
        lines.append(f"The show's own website, {site}, names this feed.")
    if ITUNES_TITLE in sources:
        lines.append("Apple Podcasts has a show of the same name at this address.")
    if INDEX_TITLE in sources:
        lines.append("Podcast Index has a show of the same name at this address.")
    check = candidate.check
    if candidate.title_match >= 0.95:
        lines.append("The title is the same.")
    elif candidate.title_match >= 0.8:
        lines.append(f'The title is nearly the same: "{check.title}".')
    elif check.title:
        lines.append(f'The title has changed, from "{old.title}" to "{check.title}".')
    if candidate.website_match:
        lines.append("The new feed names the same website as the old one.")
    elif old.homepage and check.homepage:
        lines.append(
            f"The new feed names a different website ({_site(check.homepage)}, "
            f"not {_site(old.homepage)})."
        )
    if check.episodes_download:
        lines.append("Its newest episode starts downloading.")
    return lines


def _warnings(best: Candidate, findings: RepairFindings, now: datetime) -> list[str]:
    old, check = findings.old, best.check
    notes: list[str] = []
    if old.private:
        notes.append(
            "Your old feed was private (it had a sign-in). The new address is public, "
            "so any subscriber-only episodes may not be in it."
        )
    if best.confidence == POSSIBLE:
        notes.append(
            "This is a possible match, not a sure one. Listen First, or Open Website, "
            "before you update."
        )
    newest = _parse(check.newest_date)
    if newest and (now - newest).days > _ENDED_DAYS:
        notes.append(
            f"The newest episode is from {_day(check.newest_date)}, so the show may have ended."
        )
    old_newest = _parse(old.newest_date)
    if newest and old_newest and newest < old_newest:
        notes.append("The new feed's newest episode is older than the newest one you already have.")
    if old.episode_count and check.episode_count < old.episode_count // 2:
        notes.append(
            f"The new feed has {_count(check.episode_count, 'episode')}; you have "
            f"{old.episode_count:,}. Your older episodes stay as they are."
        )
    others = len(findings.candidates) - 1
    if others > 0:
        notes.append(f"There {'is' if others == 1 else 'are'} {_count(others, 'other candidate')}.")
    return notes


def report(
    findings: RepairFindings,
    *,
    history: HistoryMatch | None = None,
    now: datetime | None = None,
) -> str:
    """The whole findings report, as plain text with headings."""
    now = now or datetime.now(UTC)
    old = findings.old
    best = findings.best
    out: list[str] = [summary(findings), ""]

    out.append("What happened to the old feed")
    out.append(f"Address: {old.feed_url}")
    if findings.failure_sentence:
        out.append(findings.failure_sentence)
    if findings.failure_run:
        out.append(f"{_count(findings.failure_run, 'check')} in a row have failed.")
    since = _day(findings.failing_since)
    if since:
        out.append(f"It has been failing since {since}.")
    if old.newest_date:
        title = f' ("{old.newest_title}")' if old.newest_title else ""
        out.append(f"The last episode you have is from {_day(old.newest_date)}{title}.")
    out.append("")

    out.append("What Cast found")
    if best is None:
        out.append("No new address was found that Cast can vouch for. The show may have ended.")
        out.append(
            "Search for This Show looks it up by name; Enter Address checks an address you know."
        )
    else:
        sure = (
            "Suggested: the evidence agrees."
            if best.confidence == SUGGESTED
            else "Possible match: some evidence agrees, some does not."
        )
        out.append(f"New address: {best.feed_url}")
        out.append(sure)
    for reason in findings.unanswered:
        out.append(reason)
    searched = _day(findings.searched_at)
    if searched:
        out.append(f"Searched on {searched}.")
    out.append("")

    if best is not None:
        out.append("The evidence")
        out.extend(evidence_lines(best, findings))
        out.append("")

        check = best.check
        out.append("Old and new")
        out.append(f"Title: {old.title or 'unknown'} / {check.title or 'unknown'}")
        if old.author or check.author:
            out.append(f"Author: {old.author or 'unknown'} / {check.author or 'unknown'}")
        if old.homepage or check.homepage:
            out.append(f"Website: {old.homepage or 'none'} / {check.homepage or 'none'}")
        out.append(f"Episodes: {old.episode_count:,} / {check.episode_count:,}")
        old_day, new_day = _day(old.newest_date), _day(check.newest_date)
        out.append(f"Newest episode: {old_day or 'unknown'} / {new_day or 'unknown'}")
        if check.newest_title:
            out.append(f'The new feed\'s newest episode: "{check.newest_title}".')
        out.append("")

        out.append("Your listening history")
        if history is None or not history.total:
            out.append("Cast will match your episodes when you update.")
        else:
            out.append(
                f"{history.matched:,} of your {_count(history.total, 'episode')} "
                "are in the new feed."
            )
            kept = [
                _count(history.played, "played episode") if history.played else "",
                _count(history.downloaded, "download") if history.downloaded else "",
                (_count(history.in_progress, "episode in progress") if history.in_progress else ""),
            ]
            kept = [k for k in kept if k]
            if kept:
                out.append("These carry over: " + ", ".join(kept) + ".")
            missing = history.total - history.matched
            if missing:
                out.append(
                    f"{_count(missing, 'older episode')} "
                    f"{'is' if missing == 1 else 'are'} not in the new feed and stay as "
                    f"{'it is' if missing == 1 else 'they are'}."
                )
        out.append("")

        notes = _warnings(best, findings, now)
        if notes:
            out.append("Things to know before you update")
            out.extend(notes)
            out.append("")

        others = [c for c in findings.candidates if c is not best]
        if others:
            out.append("Other candidates")
            for other in others:
                sure = "Suggested" if other.confidence == SUGGESTED else "Possible match"
                out.append(
                    f"{other.check.title or other.feed_url} ({sure}, "
                    f"{_count(other.check.episode_count, 'episode')}"
                    + (
                        f", newest {_day(other.check.newest_date)}"
                        if other.check.newest_date
                        else ""
                    )
                    + f"): {other.feed_url}"
                )
                out.extend("  " + line for line in evidence_lines(other, findings))
            out.append("")
    return "\n".join(out).rstrip() + "\n"
