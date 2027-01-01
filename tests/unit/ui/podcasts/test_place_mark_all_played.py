"""Mark All as Played on a place marks what the place holds, not the playing podcast."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

wx = pytest.importorskip("wx")

from quill.core.podcasts.models import PodcastEpisode, PodcastSettings, PodcastShow  # noqa: E402
from quill.core.podcasts.subscriptions import PodcastLibrary  # noqa: E402
from quill.ui.podcasts.context_menus import place_menu_rows  # noqa: E402


def _show(show_id: str, *, route: bool) -> PodcastShow:
    return PodcastShow(
        id=show_id,
        title=show_id,
        feed_url=f"https://a.test/{show_id}",
        route_to_inbox=route,
        episodes=[
            PodcastEpisode(
                guid=f"{show_id}{n}", title=f"{show_id} {n}", audio_url="https://a.test/x"
            )
            for n in range(2)
        ],
    )


@pytest.fixture
def host(monkeypatch: pytest.MonkeyPatch) -> MagicMock:
    library = PodcastLibrary(shows=[_show("in", route=True), _show("playing", route=False)])
    library.settings = PodcastSettings()
    made = MagicMock(
        frame=None,
        _podcast_library=library,
        _current_place="inbox",
        _place_opened_inbox_folder="",
        _inbox_filter_widgets=None,
        _episode_show_filter=lambda: "all",
        said=[],
        asked=[],
        saves=[],
        answer=wx.YES,
        podcast_mark_all_played=lambda: pytest.fail("that marks the playing podcast"),
    )
    made._announce = made.said.append
    made._save_podcast_library = lambda: made.saves.append(1)
    made._refresh_place = lambda **_k: None
    made._refresh_place_counts = lambda: None

    def ask(message, _title, style, *_a, **_k):
        assert style & wx.NO_DEFAULT
        made.asked.append(message)
        return made.answer

    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", ask)
    return made


def _choose(host: MagicMock, place: str) -> None:
    rows = {label.replace("&", ""): run for label, run in place_menu_rows(host, place)}
    rows["Mark All as Played..."]()


def _played(host: MagicMock) -> list[str]:
    return [e.guid for show in host._podcast_library.shows for e in show.episodes if e.played]


def test_the_inbox_marks_only_what_is_in_the_inbox(host) -> None:
    _choose(host, "inbox")
    assert _played(host) == ["in0", "in1"]
    assert "2 episodes in the Inbox as played, from 1 podcast?" in host.asked[0]
    assert host.said == ["Marked 2 episodes in the Inbox as played."]
    assert len(host.saves) == 1


def test_new_episodes_marks_every_podcast_in_it(host) -> None:
    _choose(host, "new_episodes")
    assert _played(host) == ["in0", "in1", "playing0", "playing1"]
    assert "from 2 podcasts?" in host.asked[0]


def test_no_changes_nothing(host) -> None:
    host.answer = wx.NO
    _choose(host, "inbox")
    assert _played(host) == [] and host.saves == [] and host.said == []


def test_it_warns_when_downloads_will_be_deleted(host) -> None:
    host._podcast_library.settings.delete_after_play = True
    host._podcast_library.shows[0].episodes[0].downloaded_path = "C:/kept.mp3"
    host.answer = wx.NO
    _choose(host, "inbox")
    assert "delete 1 downloaded copy" in host.asked[0]


def test_an_empty_place_asks_nothing(host) -> None:
    _choose(host, "inbox")
    host.asked.clear()
    _choose(host, "inbox")
    assert host.asked == []
