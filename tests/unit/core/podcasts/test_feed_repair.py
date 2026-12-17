"""Feed Repair: the rule, the search, the report and the bookkeeping.

Every rule case is a real show from the December 2026 Downcast check
(C:\\root\\repair.md): the sources that vouched for it and how it turned out.
No network: the search runs against a fake :class:`Sources`.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from quill.core.podcasts import feed_repair as fr
from quill.core.podcasts import feed_repair_report as report
from quill.core.podcasts import feed_repair_store as store
from quill.core.podcasts.feed_repair import Candidate, CandidateCheck, OldShow
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.models_episode import PodcastEpisode
from quill.core.podcasts.subscriptions import PodcastLibrary

NOW = datetime(2026, 12, 14, tzinfo=UTC)


def _works(title: str, homepage: str = "", episodes: int = 10) -> CandidateCheck:
    return CandidateCheck(
        loads=True,
        title=title,
        homepage=homepage,
        episode_count=episodes,
        newest_date="Tue, 08 Dec 2026 10:00:00 +0000",
        episodes_download=True,
        audio_urls=("https://new.example/1.mp3",),
    )


def _assess(old_title: str, old_home: str, sources: tuple[str, ...], check: CandidateCheck) -> str:
    old = OldShow(feed_url="https://dead.example/feed", title=old_title, homepage=old_home)
    return fr._assess(old, "https://new.example/feed", sources, check).confidence  # noqa: SLF001


# -- the rule, from the study's real cases ------------------------------------------


def test_directory_record_and_same_title_is_suggested() -> None:
    """Saints Podcast: S3 to Libsyn, vouched for by Podcast Index's record."""
    check = _works("Saints Podcast")
    assert _assess("Saints Podcast", "", (fr.RECORD, fr.GUID), check) == fr.SUGGESTED


def test_directory_record_with_a_changed_title_is_only_possible() -> None:
    """Alex Jones Show - Infowars.com became 'Alex Jones Show - AlexJones.media':
    right, but a changed title is never pre-chosen."""
    check = _works("Alex Jones Show - AlexJones.media")
    assert _assess("Alex Jones Show - Infowars.com", "", (fr.RECORD,), check) == fr.POSSIBLE


def test_same_website_and_same_title_is_suggested() -> None:
    """The Gimlet shows on Art19, found from the show's own page."""
    check = _works("The Mayan Crystal", homepage="https://gimletmedia.com/shows/mayan")
    sources = (fr.HOMEPAGE, fr.ITUNES_TITLE)
    assert (
        _assess("The Mayan Crystal", "https://www.gimletmedia.com/x", sources, check)
        == fr.SUGGESTED
    )


def test_a_title_alone_is_never_offered() -> None:
    """'The Daily Podcast' matched the New York Times' The Daily."""
    check = _works("The Daily", homepage="https://www.nytimes.com/the-daily")
    assert _assess("The Daily Podcast", "https://psd.example", (fr.ITUNES_TITLE,), check) == ""


def test_the_homepage_blog_feed_with_another_title_is_not_offered() -> None:
    """CNET's whole-site feed was offered for 'The Apple Core (video)'."""
    check = _works("CNET", homepage="https://www.cnet.com")
    assert _assess("The Apple Core (video)", "https://www.cnet.com/x", (fr.HOMEPAGE,), check) == ""


def test_a_feed_whose_episodes_do_not_download_is_never_offered() -> None:
    """Star Wars: Marvels at another address: the same dead audio."""
    check = CandidateCheck(
        loads=True, title="Star Wars: Marvels", episode_count=12, episodes_download=False
    )
    assert _assess("Star Wars: Marvels", "", (fr.RECORD,), check) == ""


def test_an_address_the_listener_typed_is_suggested_when_it_works() -> None:
    assert _assess("Anything", "", (fr.LISTENER,), _works("Something else")) == fr.SUGGESTED


def test_rank_puts_the_record_and_the_bigger_archive_first() -> None:
    def cand(url: str, sources: tuple[str, ...], episodes: int, conf: str) -> Candidate:
        return Candidate(
            feed_url=url, sources=sources, check=_works("x", episodes=episodes), confidence=conf
        )

    ranked = fr.rank([
        cand("a", (fr.HOMEPAGE,), 500, fr.SUGGESTED),
        cand("b", (fr.RECORD,), 10, fr.SUGGESTED),
        cand("c", (fr.RECORD,), 900, fr.POSSIBLE),
        cand("d", (fr.HOMEPAGE,), 900, ""),
    ])
    assert [c.feed_url for c in ranked] == ["b", "a", "c"]


@pytest.mark.parametrize(
    ("a", "b", "same"),
    [
        ("http://feeds.example.com/x/", "https://feeds.example.com/x", True),
        ("https://www.Example.com/feed", "https://example.com/feed", True),
        ("https://example.com/feed?a=1", "https://example.com/feed?a=2", False),
    ],
)
def test_same_address(a: str, b: str, same: bool) -> None:
    assert fr.same_address(a, b) is same


# -- the search ------------------------------------------------------------------------


def _sources(**over: object) -> fr.Sources:
    base = {
        "directory_record": lambda url: fr.DirectoryRecord(
            feed_url="https://feeds.libsyn.com/484773/rss",
            title="Saints Podcast",
            itunes_id="123",
            podcast_guid="g-1",
        ),
        "feed_for_guid": lambda guid: "https://feeds.libsyn.com/484773/rss",
        "feed_for_itunes_id": lambda i: "https://rss.libsyn.com/shows/484773/x.xml",
        "homepage_feeds": lambda page: [],
        "title_search": lambda title: [
            fr.TitleMatch("https://sports.example/saints", "The Saints", fr.ITUNES_TITLE)
        ],
        "check_feed": lambda url: (
            _works("Saints Podcast", episodes=152 if "feeds.libsyn" in url else 150)
            if "libsyn" in url
            else _works("The Saints", homepage="https://sports.example", episodes=766)
        ),
    }
    base.update(over)
    return fr.Sources(**base)  # type: ignore[arg-type]


OLD = OldShow(
    feed_url="https://psd-podcast.s3.amazonaws.com/XML/13-audio-eng.xml", title="Saints Podcast"
)


def test_search_merges_witnesses_and_drops_the_title_only_match() -> None:
    findings = fr.find_repair(OLD, _sources(), now=NOW)
    best = findings.best
    assert best is not None
    assert best.feed_url == "https://feeds.libsyn.com/484773/rss"
    assert set(best.sources) == {fr.RECORD, fr.GUID}
    assert best.confidence == fr.SUGGESTED
    assert all("sports.example" not in c.feed_url for c in findings.candidates)
    assert findings.status == fr.SUGGESTED


def test_a_source_that_fails_is_named_not_fatal() -> None:
    def boom(_url: str) -> None:
        raise OSError("down")

    findings = fr.find_repair(OLD, _sources(directory_record=boom), now=NOW)
    assert "Podcast Index could not be reached." in findings.unanswered


def test_a_private_feed_is_never_sent_to_a_directory() -> None:
    asked: list[str] = []
    private = OldShow(feed_url="https://x.example/feed?token=SECRET", title="Mine", private=True)
    fr.find_repair(
        private,
        _sources(
            directory_record=lambda url: asked.append(url),
            title_search=lambda title: asked.append(title) or [],
        ),
        now=NOW,
    )
    assert asked == []


def test_the_old_address_is_never_a_candidate() -> None:
    findings = fr.find_repair(
        OLD, _sources(homepage_feeds=lambda page: [OLD.feed_url.replace("https", "http")]), now=NOW
    )
    assert all(not fr.same_address(c.feed_url, OLD.feed_url) for c in findings.candidates)


def test_findings_survive_a_round_trip() -> None:
    findings = fr.find_repair(OLD, _sources(), now=NOW, failure_kind="gone", failure_run=4)
    again = fr.RepairFindings.from_dict(findings.to_dict())
    assert again is not None
    assert again.to_dict() == findings.to_dict()


# -- the report --------------------------------------------------------------------------


def test_report_answers_the_questions_in_order() -> None:
    findings = fr.find_repair(
        OLD,
        _sources(),
        now=NOW,
        failure_sentence="The host no longer has a feed at this address.",
        failure_run=4,
    )
    text = report.report(findings, history=report.HistoryMatch(152, 149, 37, 4, 1), now=NOW)
    headings = [
        "What happened to the old feed",
        "What Cast found",
        "The evidence",
        "Old and new",
        "Your listening history",
        "Things to know before you update",
        "Other candidates",
    ]
    positions = [text.index(h) for h in headings]
    assert positions == sorted(positions)
    assert text.startswith("Saints Podcast: moved to feeds.libsyn.com. Suggested. 152 episodes")
    assert "Podcast Index's record for your old address points here." in text
    assert "149 of your 152 episodes are in the new feed." in text
    assert "37 played episodes, 4 downloads, 1 episode in progress" in text
    assert "4 checks in a row have failed." in text


def test_report_for_nothing_found_says_so_plainly() -> None:
    findings = fr.RepairFindings(old=OLD, searched_at=NOW.isoformat())
    text = report.report(findings, now=NOW)
    assert text.startswith("Saints Podcast: no new address found. The show may have ended.")
    assert "The evidence" not in text


def test_report_warns_about_a_private_feed_and_an_old_show() -> None:
    old = OldShow(feed_url="https://p.example/sub/abc", title="Living Blindfully", private=True)
    check = CandidateCheck(
        loads=True,
        title="Living Blindfully",
        episode_count=306,
        newest_date="Sat, 09 Nov 2024 10:00:00 +0000",
        episodes_download=True,
    )
    cand = Candidate("https://pinecast.com/feed/livingblindfully", (fr.HOMEPAGE,), check, 1.0)
    findings = fr.RepairFindings(old=old, candidates=[cand])
    text = report.report(findings, now=NOW)
    assert "Your old feed was private" in text
    assert "so the show may have ended" in text


# -- the bookkeeping -----------------------------------------------------------------------


def _library() -> tuple[PodcastLibrary, PodcastShow]:
    show = PodcastShow(id="s1", title="Saints Podcast", feed_url=OLD.feed_url)
    show.episodes = [
        PodcastEpisode(
            guid="old-1", title="One", audio_url="https://s3.example/one.mp3", played=True
        ),
        PodcastEpisode(guid="old-2", title="Two", audio_url="https://s3.example/two.mp3"),
        PodcastEpisode(guid="gone", title="Gone", audio_url="https://s3.example/gone.mp3"),
    ]
    return PodcastLibrary(shows=[show]), show


def test_refresh_trigger_waits_three_checks_and_a_week() -> None:
    library, show = _library()
    store.note_failure(library, show, "gone", now=NOW)
    assert not store.needs_search(library, show, kind="gone", failure_run=3, now=NOW)
    later = NOW + timedelta(days=8)
    assert not store.needs_search(library, show, kind="gone", failure_run=2, now=later)
    assert store.needs_search(library, show, kind="gone", failure_run=3, now=later)
    # A temporary failure never starts a search.
    assert not store.needs_search(library, show, kind="timeout", failure_run=9, now=later)


def test_a_success_ends_the_failure_run() -> None:
    library, show = _library()
    store.note_failure(library, show, "gone", now=NOW)
    store.note_success(library, show)
    assert not store.needs_search(
        library, show, kind="gone", failure_run=5, now=NOW + timedelta(days=9)
    )


def test_a_show_in_review_is_skipped_by_refresh_until_it_leaves() -> None:
    library, show = _library()
    findings = fr.find_repair(OLD, _sources(), now=NOW)
    assert store.put_in_review(library, show, findings)
    assert store.skip_refresh(library, show)
    assert [s.id for s, _f in store.reviews(library, now=NOW)] == ["s1"]
    store.remind_later(library, show, now=NOW)
    assert store.reviews(library, now=NOW) == []
    assert store.skip_refresh(library, show)  # reminded later: still not refreshed
    assert store.reviews(library, now=NOW + timedelta(days=8))
    store.keep_old_address(library, show, now=NOW)
    assert not store.skip_refresh(library, show)
    # Kept: a search within the month is recorded but not listed.
    assert not store.put_in_review(library, show, findings)


def test_dont_suggest_again_is_for_ever() -> None:
    library, show = _library()
    store.keep_old_address(library, show, never=True, now=NOW)
    later = fr.find_repair(OLD, _sources(), now=NOW + timedelta(days=400))
    assert not store.put_in_review(library, show, later)


def test_update_carries_history_and_undo_puts_it_back() -> None:
    library, show = _library()
    new = [
        PodcastEpisode(guid="new-1", title="One", audio_url="https://libsyn.example/a/one.mp3"),
        PodcastEpisode(guid="old-2", title="Two", audio_url="https://libsyn.example/two.mp3"),
        PodcastEpisode(guid="new-3", title="Three", audio_url="https://libsyn.example/three.mp3"),
    ]
    match = store.history_match(show, new)
    assert (match.total, match.matched, match.played) == (3, 2, 1)
    applied = store.apply_repair(library, show, "https://feeds.libsyn.com/484773/rss", new)
    assert applied.matched == 2
    assert show.feed_url == "https://feeds.libsyn.com/484773/rss"
    first = show.episodes[0]
    assert (first.guid, first.played) == ("new-1", True)
    assert store.undo_last_repair(library, show)
    assert show.feed_url == OLD.feed_url
    assert [e.guid for e in show.episodes] == ["old-1", "old-2", "gone"]
    assert show.episodes[0].audio_url == "https://s3.example/one.mp3"


def test_library_saves_and_loads_repairs(tmp_path: object) -> None:
    from pathlib import Path

    from quill.core.podcasts.subscriptions import load_library, save_library

    library, show = _library()
    store.put_in_review(library, show, fr.find_repair(OLD, _sources(), now=NOW))
    save_library(Path(str(tmp_path)), library)
    again = load_library(Path(str(tmp_path)))
    assert store.findings_for(again, again.shows[0]) is not None
