"""Review Feed Repairs, against the real QUILL Cast window (repair.md).

What can go wrong is wiring: a shelved show still refreshed, a window that
opens twice, a button that changes nothing, or a search that never reaches the
list. No network: searches and feed reads are faked.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import pytest

wx = pytest.importorskip("wx")

#: A real window with its machine-wide doors closed (closed_machine_doors in
#: tests/conftest.py), so it needs no machine_global mark.
pytestmark = pytest.mark.usefixtures("closed_machine_doors")

from quill.core.podcasts import feed_repair as fr  # noqa: E402
from quill.core.podcasts import feed_repair_store as store  # noqa: E402
from quill.core.podcasts.feed_repair import Candidate, CandidateCheck  # noqa: E402

NEW = "https://new.example/feed"


def _findings(show, *, found: bool = True) -> fr.RepairFindings:
    old = store.old_show(show)
    candidates = []
    if found:
        check = CandidateCheck(
            loads=True,
            title=show.title,
            episode_count=40,
            newest_date="Tue, 08 Dec 2026 10:00:00 +0000",
            episodes_download=True,
            audio_urls=("https://new.example/1.mp3",),
        )
        candidates = [Candidate(NEW, (fr.RECORD,), check, fr.SUGGESTED)]
    return fr.RepairFindings(
        old=old, candidates=candidates, searched_at=datetime.now(UTC).isoformat()
    )


@pytest.fixture
def cast(quill_data_dir: Path, wx_app, quiet_cast_startup, close_cast):
    from quill.core.podcasts.models import PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary, save_library

    library = PodcastLibrary()
    library.add_show(PodcastShow(id="s1", title="Saints Podcast", feed_url="http://x.invalid/1"))
    library.add_show(PodcastShow(id="s2", title="Healthy Show", feed_url="http://x.invalid/2"))
    save_library(quill_data_dir, library)
    from quill.apps.podcasts import PodcastsAppFrame
    from quill.ui.dialog_contract import set_transition_announcement_policy

    frame = PodcastsAppFrame()
    said: list[str] = []
    frame._announce = lambda message, **_kw: said.append(str(message))
    frame.said = said
    try:
        yield frame
    finally:
        set_transition_announcement_policy(None)
        close_cast(frame)


def _review(cast, show_id: str = "s1", *, found: bool = True):
    show = cast._podcast_library.find_show(show_id)
    assert store.put_in_review(cast._podcast_library, show, _findings(show, found=found))
    return show


def test_the_window_opens_once_and_lists_what_needs_review(cast) -> None:
    from quill.ui.podcasts.feed_repair_window import open_feed_repairs

    _review(cast)
    window = open_feed_repairs(cast)
    assert window.frame.IsShown()
    assert window._list.GetCount() == 1
    assert "Saints Podcast" in window._list.GetString(0)
    assert "Saints Podcast" in window._findings.GetValue()
    assert window._update_btn.IsEnabled()
    assert window.summary() not in cast.said  # the first row already says it
    assert open_feed_repairs(cast) is window


def test_an_empty_list_says_so_and_disables_the_answers(cast) -> None:
    from quill.ui.podcasts.feed_repair_window import open_feed_repairs

    window = open_feed_repairs(cast)
    assert window._list.GetCount() == 0
    assert window.summary().startswith("Nothing needs review")
    assert cast.said[-1] == window.summary()  # an empty list says nothing itself
    assert not window._update_btn.IsEnabled()
    assert not window._keep_btn.IsEnabled()


def test_nothing_found_cannot_be_updated(cast) -> None:
    from quill.ui.podcasts.feed_repair_window import open_feed_repairs

    _review(cast, found=False)
    window = open_feed_repairs(cast)
    assert not window._update_btn.IsEnabled()
    assert window._keep_btn.IsEnabled()


def test_keep_old_address_takes_it_off_the_list(cast) -> None:
    from quill.ui.podcasts.feed_repair_window import open_feed_repairs

    show = _review(cast)
    window = open_feed_repairs(cast)
    window._say_later = cast.said.append
    window._on_keep()
    assert window._list.GetCount() == 0
    assert not store.in_review(cast._podcast_library, show)
    assert cast.said[-1] == (
        "Kept Saints Podcast's address. It is refreshed again. Nothing left to review."
    )


def test_remind_me_later_takes_it_off_for_now(cast) -> None:
    from quill.ui.podcasts.feed_repair_window import open_feed_repairs

    show = _review(cast)
    window = open_feed_repairs(cast)
    window._on_later()
    assert window._list.GetCount() == 0
    assert not store.in_review(cast._podcast_library, show)


def test_a_show_in_review_is_skipped_by_refresh_all(cast) -> None:
    show = _review(cast)
    healthy = cast._podcast_library.find_show("s2")
    assert store.skip_refresh(cast._podcast_library, show)
    assert not store.skip_refresh(cast._podcast_library, healthy)


def test_a_search_that_finishes_puts_the_show_in_review(cast, monkeypatch) -> None:
    from quill.ui.podcasts import feed_repair_hooks

    show = cast._podcast_library.find_show("s1")
    monkeypatch.setattr(feed_repair_hooks, "find_repair", lambda *a, **k: _findings(show))

    def submit(_name, work, *, on_success, on_failure):
        try:
            on_success("op", work())
        except Exception as error:  # noqa: BLE001
            on_failure("op", error)

    monkeypatch.setattr(cast._task_manager, "submit", submit)
    monkeypatch.setattr("quill.core.podcasts.feed_repair_sources.live_sources", lambda: object())
    seen: list[object] = []
    assert feed_repair_hooks.start_search(cast, show, quiet=True, on_done=seen.append)
    assert len(seen) == 1
    assert store.in_review(cast._podcast_library, show)
    assert any(s.endswith("In Needs Review.") for s in cast.said)


def test_safe_mode_never_searches(cast, monkeypatch) -> None:
    from quill.ui.podcasts import feed_repair_hooks

    monkeypatch.setattr(cast, "_safe_mode", True, raising=False)
    show = cast._podcast_library.find_show("s1")
    assert not feed_repair_hooks.start_search(cast, show)
    assert not feed_repair_hooks.search_enabled(cast)


def test_the_menu_and_palette_reach_the_window(cast) -> None:
    assert callable(cast.open_cast_feed_repairs)
    cast.open_cast_feed_repairs()
    assert cast._feed_repair_window.frame.IsShown()


def test_the_row_menu_has_no_repeated_access_key(cast) -> None:
    import re
    from pathlib import Path

    from quill.ui.podcasts import feed_repair_window

    text = Path(feed_repair_window.__file__).read_text("utf-8")
    block = text[text.index("entries: list[") : text.index("for label, action, enabled")]
    keys = [m.lower() for m in re.findall(r'"[^"]*&(\w)', block)]
    assert len(keys) == len(set(keys)), keys
