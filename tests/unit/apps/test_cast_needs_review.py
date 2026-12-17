"""Needs Review, Find New Address and the episode check, in the real QUILL Cast window.

repair.md: repaired feeds wait in a Needs Review row at the top of the tree,
Enter on it (or on a show under it) opens Review Feed Repairs on that show,
every refresh of many shows passes them by, a finished refresh says how many
wait, and the row disappears when the last one is dealt with. Find New Address
is one command on every show menu and in Feed Check (podcastfix.md item 8).
podcastfix.md item 5: a feed that loads while its newest episodes are gone.

No network: searches and episode reads are faked; the task pools run inline.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from time import monotonic

import pytest

wx = pytest.importorskip("wx")

#: A real window with its machine-wide doors closed (closed_machine_doors in
#: tests/conftest.py), so it needs no machine_global mark.
pytestmark = pytest.mark.usefixtures("closed_machine_doors")

from quill.core.podcasts import check_state  # noqa: E402
from quill.core.podcasts import feed_repair as fr  # noqa: E402
from quill.core.podcasts import feed_repair_store as store  # noqa: E402
from quill.core.podcasts.feed_repair import Candidate, CandidateCheck  # noqa: E402
from quill.core.podcasts.models_episode import PodcastEpisode  # noqa: E402

NEW = "https://new.example/feed"


def _findings(show, *, found: bool = True) -> fr.RepairFindings:
    return _findings_for(store.old_show(show), found=found)


def _findings_for(old, *, found: bool = True) -> fr.RepairFindings:
    candidates = []
    if found:
        check = CandidateCheck(
            loads=True,
            title=old.title,
            episode_count=40,
            newest_date="Tue, 08 Dec 2026 10:00:00 +0000",
            episodes_download=True,
        )
        candidates = [Candidate(NEW, (fr.RECORD,), check, title_match=1.0, confidence=fr.SUGGESTED)]
    return fr.RepairFindings(
        old=old, candidates=candidates, searched_at=datetime.now(UTC).isoformat()
    )


class _Inline:
    """Runs Feed Repair's work at once, on the calling thread; any other task
    goes to the frame's own task manager as usual."""

    def __init__(self, real=None) -> None:
        self.names: list[str] = []
        self._real = real

    def submit(self, name, work, *, on_success, on_failure, **kw):
        if self._real is not None and not name.startswith("podcast-feed-repair"):
            return self._real(name, work, on_success=on_success, on_failure=on_failure, **kw)
        self.names.append(name)
        try:
            result = work()
        except Exception as error:  # noqa: BLE001
            on_failure(name, error)
        else:
            on_success(name, result)


@pytest.fixture
def cast(quill_data_dir: Path, wx_app, quiet_cast_startup, close_cast, monkeypatch):
    from quill.core.podcasts.models import PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary, save_library

    library = PodcastLibrary()
    library.add_show(PodcastShow(id="s1", title="Saints Podcast", feed_url="http://x.invalid/1"))
    library.add_show(PodcastShow(id="s2", title="Healthy Show", feed_url="http://x.invalid/2"))
    save_library(quill_data_dir, library)
    from quill.apps.podcasts import PodcastsAppFrame
    from quill.ui.dialog_contract import set_transition_announcement_policy
    from quill.ui.podcasts import feed_repair_hooks

    frame = PodcastsAppFrame()
    said: list[str] = []
    frame._announce = lambda message, **_kw: said.append(str(message))
    frame.said = said
    monkeypatch.setattr(frame._task_manager, "submit", _Inline(frame._task_manager.submit).submit)
    pool = _Inline()
    monkeypatch.setattr(feed_repair_hooks, "_episode_pool", lambda _host: pool)
    monkeypatch.setattr("quill.core.podcasts.feed_repair_sources.live_sources", lambda: object())
    frame.pool = pool
    try:
        yield frame
    finally:
        set_transition_announcement_policy(None)
        close_cast(frame)


def _run_until(predicate, timeout: float = 3) -> None:
    app = wx.GetApp()
    deadline = monotonic() + timeout

    def check():
        if predicate() or monotonic() >= deadline:
            app.ExitMainLoop()

    timer = wx.PyTimer(check)
    timer.Start(10)
    try:
        app.MainLoop()
    finally:
        timer.Stop()
    assert predicate()


def _tree_settled(cast) -> None:
    cast.frame.Show()
    cast.show_place("podcasts")
    cast._reload_library_tree()
    _run_until(lambda: getattr(cast, "_cast_tree_chunks", None) is None)


def _review(cast, show_id: str = "s1", *, found: bool = True):
    show = cast._podcast_library.find_show(show_id)
    assert store.put_in_review(cast._podcast_library, show, _findings(show, found=found))
    return show


class _Activate:
    def Skip(self, *_a) -> None:  # noqa: N802 - wx's name
        pass


# -- the Needs Review row --------------------------------------------------------------


def test_needs_review_is_the_first_row_with_its_count(cast) -> None:
    _review(cast)
    _tree_settled(cast)
    tree = cast._shows_tree
    first, _cookie = tree.GetFirstChild(tree.GetRootItem())
    assert tree.GetItemData(first) == ("review", "needs_review")
    assert tree.GetItemText(first) == "Needs Review (1)"
    child, _cookie = tree.GetFirstChild(first)
    assert tree.GetItemData(child) == ("review_show", "s1")
    assert tree.GetItemText(child).startswith("Saints Podcast: moved to new.example.")
    # Like Favorites: the show also stays where it lives.
    assert ("show", "s1") in cast._cast_tree_items


def test_enter_on_needs_review_opens_review_feed_repairs(cast) -> None:
    _review(cast)
    _tree_settled(cast)
    cast._shows_tree.SelectItem(cast._cast_tree_items[("review", "needs_review")])
    cast._on_library_activated(_Activate())
    window = cast._feed_repair_window
    assert window.frame.IsShown()
    assert window._list.GetCount() == 1


def test_enter_on_a_show_in_needs_review_opens_the_window_on_that_show(cast) -> None:
    _review(cast, "s1")
    _review(cast, "s2")
    _tree_settled(cast)
    cast._shows_tree.SelectItem(cast._cast_tree_items[("review_show", "s2")])
    cast._on_library_activated(_Activate())
    window = cast._feed_repair_window
    assert window._list.GetCount() == 2
    show, _findings_ = window._selected()
    assert show.id == "s2"


def test_the_row_menu_leads_with_what_enter_does(cast) -> None:
    _review(cast)
    _tree_settled(cast)
    for key in (("review", "needs_review"), ("review_show", "s1")):
        cast._shows_tree.SelectItem(cast._cast_tree_items[key])
        entries = cast._library_context_entries()
        assert [label for label, _run in entries] == ["&Review Feed Repairs..."]
    entries[0][1]()
    assert cast._feed_repair_window.frame.IsShown()


def test_f1_on_needs_review_says_what_it_is(cast) -> None:
    from quill.ui import app_context_help

    _review(cast)
    _tree_settled(cast)
    cast._shows_tree.SelectItem(cast._cast_tree_items[("review", "needs_review")])
    said = app_context_help.selection_help_of(cast._shows_tree)
    assert said.startswith("Needs Review: podcasts whose feeds stopped working")
    cast._shows_tree.SelectItem(cast._cast_tree_items[("show", "s2")])
    assert app_context_help.selection_help_of(cast._shows_tree) == ""


def test_the_row_disappears_when_the_last_show_is_dealt_with(cast) -> None:
    from quill.ui.podcasts.feed_repair_window import open_feed_repairs

    _review(cast)
    _tree_settled(cast)
    assert ("review", "needs_review") in cast._cast_tree_items
    window = open_feed_repairs(cast)
    window._say_later = cast.said.append
    window._on_keep()
    _run_until(lambda: getattr(cast, "_cast_tree_chunks", None) is None)
    assert ("review", "needs_review") not in cast._cast_tree_items
    first, _cookie = cast._shows_tree.GetFirstChild(cast._shows_tree.GetRootItem())
    assert cast._shows_tree.GetItemData(first)[0] != "review"


# -- refresh skips it, and says how many wait ---------------------------------------------


def test_refresh_all_skips_a_show_in_needs_review_and_a_named_refresh_does_not(cast) -> None:
    _review(cast)
    monitor = cast._podcast_check_monitor
    try:
        monitor.check_now(force=True, defer_start=True)
        assert monitor.last_started_ids == ["s2"]
        monitor.cancel_all()
        monitor.check_now(force=True, defer_start=True, show_ids={"s1"})
        assert monitor.last_started_ids == ["s1"]
    finally:
        monitor.cancel_all()


def test_the_refresh_summary_says_how_many_feeds_have_moved(cast) -> None:
    from quill.ui.podcasts import check_run

    _review(cast)
    run = check_run.start(cast, ["s2"])
    check_run.step(cast, "s2")
    assert run.review_line == "1 feed has moved; it is in Needs Review."
    assert check_run.finish_sentence(run) == (
        "Checked 1 feed: nothing new. 1 feed has moved; it is in Needs Review."
    )


# -- Find New Address ------------------------------------------------------------------


def _search_finds(monkeypatch, **kw) -> list[object]:
    from quill.ui.podcasts import feed_repair_hooks

    asked: list[object] = []

    def fake(old, _sources, **_kw):
        asked.append(old)
        return _findings_for(old, **kw)

    monkeypatch.setattr(feed_repair_hooks, "find_repair", fake)
    return asked


def test_find_new_address_on_the_show_menu_finds_and_puts_it_in_review(cast, monkeypatch) -> None:
    asked = _search_finds(monkeypatch)
    show = cast._podcast_library.find_show("s1")
    _tree_settled(cast)
    cast._shows_tree.SelectItem(cast._cast_tree_items[("show", "s1")])
    labels = [label for label, _run in cast._library_context_entries()]
    assert "Find &New Address..." in labels
    cast._on_library_find_new_address()
    assert len(asked) == 1
    assert cast.said[0] == "Looking for where Saints Podcast went..."
    assert cast.said[-1] == (
        "Saints Podcast: moved to new.example. Suggested. 40 episodes, newest 8 "
        "December 2026. In Needs Review."
    )
    assert store.in_review(cast._podcast_library, show)
    _run_until(lambda: getattr(cast, "_cast_tree_chunks", None) is None)
    assert ("review_show", "s1") in cast._cast_tree_items


def test_find_new_address_that_finds_nothing_says_so_and_lists_nothing(cast, monkeypatch) -> None:
    from quill.ui.podcasts.feed_repair_hooks import find_new_address

    _search_finds(monkeypatch, found=False)
    show = cast._podcast_library.find_show("s2")
    assert find_new_address(cast, show)
    assert cast.said[-1] == "No new address was found for Healthy Show. The show may have ended."
    assert not store.in_review(cast._podcast_library, show)
    assert not store.skip_refresh(cast._podcast_library, show)  # still refreshed


def test_find_new_address_for_a_private_feed_says_its_address_was_kept_private(
    cast, monkeypatch
) -> None:
    from quill.core.podcasts import feed_repair_sources
    from quill.ui.podcasts import feed_repair_hooks

    show = cast._podcast_library.find_show("s1")
    show.feed_username = "member"
    asked: list[str] = []

    def sources():
        return fr.Sources(
            directory_record=lambda url: asked.append(url),
            feed_for_guid=lambda guid: "",
            feed_for_itunes_id=lambda itunes_id: "",
            homepage_feeds=lambda page: [],
            title_search=lambda title: asked.append(title) or [],
            check_feed=lambda url: CandidateCheck(),
        )

    monkeypatch.setattr(feed_repair_sources, "live_sources", sources)
    monkeypatch.setattr(feed_repair_hooks, "find_repair", fr.find_repair)
    assert feed_repair_hooks.find_new_address(cast, show)
    assert asked == []  # neither the address nor the title went to a directory
    assert cast.said[-1] == (
        "No new address was found for Saints Podcast. The show may have ended. Its "
        "feed is private, so its address was not sent to any podcast directory; Add "
        "Podcast can find the show by name."
    )


def test_feed_check_runs_the_same_find_new_address(cast, monkeypatch) -> None:
    from quill.ui.podcasts import feed_repair_hooks
    from quill.ui.podcasts.feed_check_dialog import open_feed_check

    ran: list[str] = []
    monkeypatch.setattr(
        feed_repair_hooks, "find_new_address", lambda host, show: ran.append(show.id) or True
    )
    show = cast._podcast_library.find_show("s1")
    check_state.record_failure(cast._podcast_library, show, kind="gone", reason="Removed.")
    window = open_feed_check(cast)
    assert window._find_btn.GetLabel() == "Find &New Address..."
    index = next(i for i, row in enumerate(window._rows) if row.show_id == "s1")
    window._list.Select(index)
    window._on_selected(None)
    assert window._find_btn.IsEnabled()
    window._on_find_new_address()
    assert ran == ["s1"]


def test_safe_mode_finds_nothing_and_offers_nothing(cast, monkeypatch) -> None:
    from quill.ui.podcasts.feed_repair_hooks import find_new_address

    monkeypatch.setattr(cast, "_safe_mode", True, raising=False)
    show = cast._podcast_library.find_show("s1")
    assert not find_new_address(cast, show)
    assert cast.said[-1] == "Finding podcasts is disabled in Safe Mode."


# -- podcastfix.md item 5: the episode check ---------------------------------------------


def _with_episodes(cast, show_id: str = "s2"):
    show = cast._podcast_library.find_show(show_id)
    show.episodes = [
        PodcastEpisode(
            guid=f"e{n}",
            title=f"Episode {n}",
            audio_url=f"https://media.example/{n}.mp3",
            published=f"2026-12-{10 + n:02d}T10:00:00+00:00",
        )
        for n in range(3)
    ]
    return show


def test_a_refresh_notices_a_feed_whose_episodes_are_gone_once_a_day(cast, monkeypatch) -> None:
    from quill.core.podcasts import feed_repair_sources
    from quill.ui.podcasts import feed_repair_hooks

    opened: list[list[str]] = []
    monkeypatch.setattr(
        feed_repair_sources, "newest_episodes_gone", lambda urls: opened.append(urls) or True
    )
    show = _with_episodes(cast)
    feed_repair_hooks.after_success(cast, show)
    # The newest two, newest first.
    assert opened == [["https://media.example/2.mp3", "https://media.example/1.mp3"]]
    assert check_state.episodes_gone_since(cast._podcast_library, show) is not None
    assert cast.said[-1].startswith("Healthy Show's feed loads, but its newest episodes")
    # The next refresh within the day opens nothing.
    said = len(cast.said)
    feed_repair_hooks.after_success(cast, show)
    assert len(opened) == 1
    assert len(cast.said) == said


def test_episodes_still_gone_a_day_later_start_a_search(cast, monkeypatch) -> None:
    from quill.core.podcasts import feed_repair_sources
    from quill.ui.podcasts import feed_repair_hooks

    monkeypatch.setattr(feed_repair_sources, "newest_episodes_gone", lambda urls: True)
    searched: list[dict] = []
    monkeypatch.setattr(
        feed_repair_hooks, "start_search", lambda host, show, **kw: searched.append(kw) or True
    )
    show = _with_episodes(cast)
    library = cast._podcast_library
    yesterday = datetime.now(UTC) - timedelta(days=1, hours=1)
    check_state.record_episode_check(library, show, True, now=yesterday)
    feed_repair_hooks.after_success(cast, show)
    assert len(searched) == 1
    assert searched[0]["kind"] == store.EPISODES_GONE
    assert searched[0]["list_not_found"] is False  # a feed that loads keeps refreshing


def test_a_private_feed_and_safe_mode_are_never_episode_checked(cast, monkeypatch) -> None:
    from quill.ui.podcasts import feed_repair_hooks

    show = _with_episodes(cast)
    show.feed_username = "member"
    assert not feed_repair_hooks.check_episodes(cast, show)
    show.feed_username = ""
    monkeypatch.setattr(cast, "_safe_mode", True, raising=False)
    assert not feed_repair_hooks.check_episodes(cast, show)
    assert cast.pool.names == []
