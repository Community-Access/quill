"""Needs Review, the episode check and one Find New Address: the pure halves.

repair.md (Needs Review as a view at the top of the tree, the refresh summary
line) and podcastfix.md items 5 (a feed that loads while its episodes are
gone) and 8 (one search, with the old finder's history handling kept). No
network: the episode reads are faked.
"""

from __future__ import annotations

import urllib.error
from datetime import UTC, datetime, timedelta

import pytest

from quill.core.podcasts import check_state, feed_health, library_view
from quill.core.podcasts import feed_repair as fr
from quill.core.podcasts import feed_repair_sources as sources
from quill.core.podcasts import feed_repair_store as store
from quill.core.podcasts.feed_repair import Candidate, CandidateCheck
from quill.core.podcasts.models import PodcastShow
from quill.core.podcasts.models_episode import PodcastEpisode
from quill.core.podcasts.subscriptions import PodcastLibrary, merge_episodes

NOW = datetime(2026, 12, 14, 12, tzinfo=UTC)
NEW = "https://feeds.libsyn.com/484773/rss"


def _library() -> tuple[PodcastLibrary, PodcastShow, PodcastShow]:
    moved = PodcastShow(id="s1", title="Saints Podcast", feed_url="https://s3.example/feed.xml")
    moved.episodes = [
        PodcastEpisode(guid="old-1", title="One", audio_url="https://s3.example/one.mp3"),
        PodcastEpisode(guid="old-2", title="Two", audio_url="https://s3.example/two.mp3"),
    ]
    healthy = PodcastShow(id="s2", title="Healthy Show", feed_url="https://ok.example/feed")
    return PodcastLibrary(shows=[moved, healthy]), moved, healthy


def _findings(show: PodcastShow, *, found: bool = True) -> fr.RepairFindings:
    candidates = []
    if found:
        check = CandidateCheck(
            loads=True,
            title=show.title,
            episode_count=152,
            newest_date="Tue, 08 Dec 2026 10:00:00 +0000",
            episodes_download=True,
        )
        candidates = [Candidate(NEW, (fr.RECORD,), check, title_match=1.0, confidence=fr.SUGGESTED)]
    return fr.RepairFindings(
        old=store.old_show(show), candidates=candidates, searched_at=NOW.isoformat()
    )


# -- Needs Review in the tree -------------------------------------------------------


def test_needs_review_leads_the_tree_with_its_count_and_its_shows() -> None:
    library, moved, _healthy = _library()
    assert store.put_in_review(library, moved, _findings(moved))
    nodes = library_view.library_nodes(library, library.shows)
    first = nodes[0]
    assert (first.kind, first.id, first.label) == ("review", "needs_review", "Needs Review (1)")
    assert [(c.kind, c.id) for c in first.children] == [("review_show", "s1")]
    assert first.children[0].label.startswith("Saints Podcast: moved to feeds.libsyn.com.")
    # Like Favorites, a view: the show is still in the library tree itself.
    assert any(n.kind == "show" and n.id == "s1" for n in nodes[1:])


def test_needs_review_disappears_when_nothing_waits() -> None:
    library, moved, _healthy = _library()
    assert all(n.kind != "review" for n in library_view.library_nodes(library, library.shows))
    store.put_in_review(library, moved, _findings(moved))
    store.keep_old_address(library, moved, now=NOW)
    assert all(n.kind != "review" for n in library_view.library_nodes(library, library.shows))


# -- the refresh summary line -------------------------------------------------------


def test_review_line_counts_moved_and_lost_feeds_apart() -> None:
    library, moved, healthy = _library()
    assert store.review_line(library) == ""
    store.put_in_review(library, moved, _findings(moved))
    assert store.review_line(library) == "1 feed has moved; it is in Needs Review."
    store.put_in_review(library, healthy, _findings(healthy, found=False))
    assert store.review_line(library) == (
        "1 feed has moved; it is in Needs Review. 1 feed stopped working and no new "
        "address was found; it is in Needs Review."
    )


def test_review_line_says_how_many_have_moved() -> None:
    library, moved, healthy = _library()
    store.put_in_review(library, moved, _findings(moved))
    store.put_in_review(library, healthy, _findings(healthy))
    assert store.review_line(library) == "2 feeds have moved; they are in Needs Review."


# -- Find New Address's bookkeeping -------------------------------------------------


def test_a_deliberate_search_lists_a_show_the_listener_once_kept() -> None:
    library, moved, _healthy = _library()
    store.keep_old_address(library, moved, never=True, now=NOW)
    assert not store.put_in_review(library, moved, _findings(moved))
    assert store.put_in_review(library, moved, _findings(moved), deliberate=True)
    assert store.in_review(library, moved)


def test_a_search_that_is_only_noted_lists_nothing_and_waits_a_month() -> None:
    library, moved, _healthy = _library()
    store.note_searched(library, moved, _findings(moved, found=False))
    assert not store.in_review(library, moved)
    assert not store.skip_refresh(library, moved)
    gone = NOW - timedelta(days=2)
    assert not store.needs_episode_search(library, moved, gone, now=NOW + timedelta(days=5))
    assert store.needs_episode_search(library, moved, gone, now=NOW + timedelta(days=31))


def test_a_saved_sign_in_never_follows_a_repair_to_a_new_host() -> None:
    library, moved, _healthy = _library()
    moved.feed_username = "listener"
    store.apply_repair(library, moved, NEW, [])
    assert moved.feed_username == ""
    assert store.undo_last_repair(library, moved)
    assert moved.feed_username == "listener"


def test_a_sign_in_stays_when_the_repair_keeps_the_host() -> None:
    library, moved, _healthy = _library()
    moved.feed_username = "listener"
    store.apply_repair(library, moved, "https://s3.example/feed-2.xml", [])
    assert moved.feed_username == "listener"


# -- podcastfix.md item 8: one search, and the old finder's history handling ---------


def test_update_matches_by_guid_then_file_name_then_title_and_date() -> None:
    library, show, _healthy = _library()
    show.episodes = [
        PodcastEpisode(guid="g-1", title="By GUID", audio_url="https://old.example/a.mp3"),
        PodcastEpisode(
            guid="old-2", title="By File", audio_url="https://old.example/x/b.mp3", played=True
        ),
        PodcastEpisode(
            guid="old-3",
            title="By  Title",
            audio_url="https://old.example/c.mp3",
            published="2026-12-01T10:00:00+00:00",
            position_ms=60_000,
        ),
        PodcastEpisode(guid="old-4", title="Only Old", audio_url="https://old.example/d.mp3"),
    ]
    new = [
        PodcastEpisode(guid="g-1", title="By GUID", audio_url="https://new.example/a1.mp3"),
        PodcastEpisode(
            guid="new-2", title="Renamed", audio_url="https://cdn.example/track/b.mp3?x=1"
        ),
        PodcastEpisode(
            guid="new-3",
            title="by title",
            audio_url="https://new.example/c-new.mp3",
            published="2026-12-01T10:00:00+00:00",
        ),
        PodcastEpisode(guid="new-5", title="Brand New", audio_url="https://new.example/e.mp3"),
    ]
    match = store.history_match(show, new)
    assert (match.total, match.matched, match.played, match.in_progress) == (4, 3, 1, 1)
    store.apply_repair(library, show, NEW, new)
    # No flood: the next refresh of the new feed adds only the one new episode,
    # and the played and half-heard states are where they were.
    assert merge_episodes(show, new) == 1
    by_guid = {e.guid: e for e in show.episodes}
    assert by_guid["new-2"].played  # matched by its audio file's name
    assert by_guid["new-3"].position_ms == 60_000  # matched by title and date
    assert "old-4" in by_guid  # only the old feed had it: kept as it was


# -- podcastfix.md item 5: a feed that loads while its episodes are gone ----------


def test_the_episode_check_runs_at_most_once_a_day() -> None:
    library, show, _healthy = _library()
    assert check_state.episode_check_due(library, show, now=NOW)
    check_state.record_episode_check(library, show, None, now=NOW)
    assert not check_state.episode_check_due(library, show, now=NOW + timedelta(hours=23))
    assert check_state.episode_check_due(library, show, now=NOW + timedelta(hours=24))


def test_episodes_gone_is_recorded_once_and_cleared_when_one_starts() -> None:
    library, show, _healthy = _library()
    assert check_state.record_episode_check(library, show, True, now=NOW)
    assert not check_state.record_episode_check(library, show, True, now=NOW + timedelta(1))
    assert check_state.episodes_gone_since(library, show) == NOW
    # "Could not tell" changes nothing.
    check_state.record_episode_check(library, show, None, now=NOW + timedelta(2))
    assert check_state.episodes_gone_since(library, show) == NOW
    check_state.record_episode_check(library, show, False, now=NOW + timedelta(3))
    assert check_state.episodes_gone_since(library, show) is None


def test_feed_check_shows_episodes_gone_and_offers_a_search() -> None:
    library, show, _healthy = _library()
    check_state.record_success(library, show, now=NOW)
    assert feed_health.row_for(library, show, now=NOW).status == "OK"
    check_state.record_episode_check(library, show, True, now=NOW)
    row = feed_health.row_for(library, show, now=NOW)
    assert row.rank == feed_health.EPISODES_GONE_RANK
    assert row.status.startswith("Episodes gone: the feed loads")
    assert row.worth_a_search
    rows = feed_health.rows(library, now=NOW)
    assert rows[0].show_id == "s1"
    assert "1 with episodes gone" in feed_health.summary(rows)


def test_feed_check_lists_shows_in_review_as_not_refreshed() -> None:
    library, show, _healthy = _library()
    check_state.record_failure(library, show, now=NOW, kind="gone")
    store.put_in_review(library, show, _findings(show))
    row = feed_health.row_for(library, show, now=NOW)
    assert row.status.startswith("In review, not refreshed")
    assert not row.is_failing  # Retry All Failed passes it by, as every refresh does
    summary = feed_health.summary(feed_health.rows(library, now=NOW))
    assert "1 in review, not refreshed" in summary
    assert "failing" not in summary


def test_episodes_gone_is_a_repair_trigger_a_day_later() -> None:
    library, show, _healthy = _library()
    assert not store.needs_episode_search(library, show, None, now=NOW)
    assert not store.needs_episode_search(library, show, NOW, now=NOW + timedelta(hours=12))
    assert store.needs_episode_search(library, show, NOW, now=NOW + timedelta(days=1))
    store.put_in_review(library, show, _findings(show))
    assert not store.needs_episode_search(library, show, NOW, now=NOW + timedelta(days=2))


@pytest.mark.parametrize(
    ("answers", "gone"),
    [
        ([True], False),
        ([False, True], False),
        ([False, False], True),
        ([False, None], None),
        ([None, None], None),
    ],
)
def test_newest_episodes_gone_reads_the_second_only_when_the_first_fails(
    monkeypatch: pytest.MonkeyPatch, answers: list[bool | None], gone: bool | None
) -> None:
    asked: list[str] = []
    replies = iter(answers)

    def fake(url: str) -> bool | None:
        asked.append(url)
        return next(replies)

    monkeypatch.setattr(sources, "_episode_starts", fake)
    assert sources.newest_episodes_gone(["https://a/1.mp3", "https://a/2.mp3"]) is gone
    assert len(asked) == len(answers)


def test_a_404_is_gone_and_a_busy_server_is_not(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.podcasts import feed_auth

    def refuse(code: int):
        def opener(request, **_kw):
            raise urllib.error.HTTPError(request.full_url, code, "no", {}, None)

        return opener

    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", refuse(404))
    assert sources._episode_starts("https://gone.example/1.mp3") is False  # noqa: SLF001
    monkeypatch.setattr(feed_auth, "urlopen_auth_safe", refuse(503))
    assert sources._episode_starts("https://busy.example/1.mp3") is None  # noqa: SLF001
