"""Clear Inbox: queue what you want, then clear the rest, with one Undo step."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core.podcasts.inbox import inbox_pairs  # noqa: E402
from quill.core.podcasts.models import PodcastEpisode, PodcastSettings, PodcastShow  # noqa: E402
from quill.core.podcasts.subscriptions import PodcastLibrary  # noqa: E402
from quill.ui import undo_last_ui  # noqa: E402
from quill.ui.podcasts import clear_inbox, context_menus  # noqa: E402


@pytest.fixture
def host(monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    episodes = [
        PodcastEpisode(guid=f"e{n}", title=f"Episode {n}", audio_url=f"https://a.test/{n}.mp3")
        for n in range(3)
    ]
    episodes[0].downloaded_path = "C:/kept.mp3"
    library = PodcastLibrary(
        shows=[PodcastShow(id="s", title="Daily", feed_url="https://a.test/f", episodes=episodes)]
    )
    library.settings = PodcastSettings(inbox_mode="exclude")
    library.queue_episode("s", "e1", "test")
    made = SimpleNamespace(
        frame=None,
        _podcast_library=library,
        _current_place="inbox",
        mode="all",
        said=[],
        asked=[],
        saves=0,
        answer=wx.YES,
        undo=[],
    )
    made._episode_show_filter = lambda: made.mode
    made._announce = made.said.append
    made._save_podcast_library = lambda: setattr(made, "saves", made.saves + 1)
    made._refresh_place = lambda **_k: None
    made._refresh_place_counts = lambda: None
    made.shown = []
    made.show_place = lambda place, **_k: made.shown.append(place)

    def ask(message, *_a, **_k):
        made.asked.append(message)
        return made.answer

    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", ask)
    monkeypatch.setattr(
        undo_last_ui, "remember", lambda verb, *_a, **_k: made.undo.append((verb, _a[2]))
    )
    return made


def _waiting(host: SimpleNamespace) -> list[str]:
    return [episode.guid for _show, episode in inbox_pairs(host._podcast_library)]


def test_it_empties_the_inbox_and_changes_nothing_else(host) -> None:
    clear_inbox.clear_inbox(host)
    library = host._podcast_library
    assert _waiting(host) == []
    assert len(host.asked) == 1 and "3 episodes" in host.asked[0]
    assert [item.episode_guid for item in library.queue] == ["e1"]
    assert not any(episode.played for episode in library.shows[0].episodes)
    assert library.shows[0].episodes[0].downloaded_path == "C:/kept.mp3"
    assert host.said[-1].startswith("Cleared 3 episodes from the Inbox.")
    assert host.saves == 1


def test_one_undo_brings_them_all_back(host) -> None:
    clear_inbox.clear_inbox(host)
    assert [verb for verb, _undo in host.undo] == ["Clear Inbox"]
    host.undo[0][1]()
    assert _waiting(host) == ["e0", "e1", "e2"]


def test_no_leaves_everything(host) -> None:
    host.answer = wx.NO
    clear_inbox.clear_inbox(host)
    assert len(_waiting(host)) == 3
    assert host.saves == 0 and host.undo == []


def test_only_what_is_listed_is_cleared_and_it_says_so(host) -> None:
    host.mode = "downloaded"
    clear_inbox.clear_inbox(host)
    assert "1 episode" in host.asked[0]
    assert "2 episodes not shown in the list will stay" in host.asked[0]
    assert _waiting(host) == ["e1", "e2"]
    assert "2 episodes not shown stayed." in host.said[-1]


def test_an_empty_inbox_asks_nothing(host) -> None:
    clear_inbox.clear_inbox(host)
    host.asked.clear()
    clear_inbox.clear_inbox(host)
    assert host.asked == []
    assert host.said[-1] == "The Inbox is already empty."


def _opens_queue(host: SimpleNamespace) -> None:
    host._podcast_library.extra_settings["inbox_clear_opens_queue"] = True


def test_it_stays_put_unless_asked_to_open_the_queue(host) -> None:
    clear_inbox.clear_inbox(host)
    assert host.shown == []
    assert "Play Queue" not in host.said[-1]


def test_it_can_open_the_queue_and_says_so_once(host) -> None:
    _opens_queue(host)
    clear_inbox.clear_inbox(host)
    assert host.shown == ["queue"]
    assert len(host.said) == 1
    assert "Cleared 3 episodes from the Inbox. Now in the Play Queue." in host.said[0]


def test_an_empty_queue_keeps_you_where_you_are(host) -> None:
    _opens_queue(host)
    host._podcast_library.queue.clear()
    clear_inbox.clear_inbox(host)
    assert host.shown == []
    assert "The Play Queue is empty" in host.said[-1]


def test_cancelling_opens_nothing(host) -> None:
    _opens_queue(host)
    host.answer = wx.NO
    clear_inbox.clear_inbox(host)
    assert host.shown == [] and host.said == []


def test_a_typed_filter_limits_it(host) -> None:
    field = SimpleNamespace(GetValue=lambda: "episode 2")
    host._inbox_filter_widgets = (None, field)
    clear_inbox.clear_inbox(host)
    assert _waiting(host) == ["e0", "e1"]


def test_the_inbox_menu_offers_it_first() -> None:
    from unittest.mock import MagicMock

    labels = [label for label, _run in context_menus.place_menu_rows(MagicMock(), "inbox")]
    assert labels[0].replace("&", "") == "Clear Inbox..."
    assert not any(
        "Clear Inbox" in label.replace("&", "")
        for label, _run in context_menus.place_menu_rows(MagicMock(), "new_episodes")
    )
