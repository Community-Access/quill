"""Post What's Playing to Mastodon, in QUILL Player, QUILL Cast and Quill Radio."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import app_keymaps
from quill.core.mastodon import accounts
from quill.ui import mastodon_dialogs, share_listening

wx = pytest.importorskip("wx")


class _Box:
    """The compose box, recorded; Cancel unless a test says Post."""

    opened: list[dict[str, Any]] = []
    answer = wx.ID_CANCEL

    def __init__(self, _parent: Any, **kwargs: Any) -> None:
        type(self).opened.append(kwargs)
        self.posted_url = "https://social.example/1"

    def show(self) -> int:
        return type(self).answer


@pytest.fixture
def box(monkeypatch: pytest.MonkeyPatch) -> type[_Box]:
    monkeypatch.setattr(_Box, "opened", [])
    monkeypatch.setattr(_Box, "answer", wx.ID_CANCEL)
    monkeypatch.setattr(mastodon_dialogs, "MastodonComposeDialog", _Box)
    monkeypatch.setattr(accounts, "list_accounts", lambda: [SimpleNamespace(id="a")])
    monkeypatch.setattr(accounts, "default_account_id", lambda: "a")
    return _Box


def _host(**extra: Any) -> Any:
    said: list[str] = []
    return SimpleNamespace(frame=None, _announce=said.append, said=said, _safe_mode=False, **extra)


def _texts(box: type[_Box]) -> list[str]:
    return [row["initial_text"] for row in box.opened]


# -- Quill Radio ---------------------------------------------------------------


def _radio(track: str = "", **station: Any) -> Any:
    row = {"name": "WXYZ", "homepage": "https://wxyz.example.com/", "is_recording": False}
    row.update(station)
    state = SimpleNamespace(station=SimpleNamespace(**row))
    return _host(_radio_controller=SimpleNamespace(state=state), _radio_track_title=track)


def test_radio_posts_the_song_the_station_and_its_page(box: type[_Box]) -> None:
    share_listening.post_playing_station(_radio("Artist - Song"))
    assert _texts(box) == ["Listening to Song by Artist on WXYZ\nhttps://wxyz.example.com/"]


def test_radio_leaves_out_the_feed_a_recording_came_from(box: type[_Box]) -> None:
    share_listening.post_playing_station(
        _radio(is_recording=True, homepage="https://feeds.example.com/private-key")
    )
    assert _texts(box) == ["Listening to WXYZ"]


def test_radio_with_nothing_on_says_so(box: type[_Box]) -> None:
    host = _host(_radio_controller=SimpleNamespace(state=SimpleNamespace(station=None)))
    share_listening.post_playing_station(host)
    assert box.opened == [] and host.said == [share_listening.NOTHING_PLAYING]


# -- QUILL Cast ----------------------------------------------------------------


def _cast(**show_fields: Any) -> Any:
    from quill.core.podcasts.models import PodcastShow
    from quill.core.podcasts.models_episode import PodcastEpisode

    episode = PodcastEpisode(
        guid="e", title="My name for it", audio_url="https://x.example/a.mp3?key=1"
    )
    episode.feed_title = "Episode One"
    show = PodcastShow(id="s", title="My show", feed_url="https://x.example/feed?key=1")
    show.feed_title, show.homepage = "The Show", "https://show.example.com/"
    show.episodes = [episode]
    for name, value in show_fields.items():
        setattr(show, name, value)
    controller = SimpleNamespace(
        state=SimpleNamespace(show_id="s", episode_guid="e"), position_ms=lambda: 65_000
    )
    library = SimpleNamespace(find_show=lambda sid: show if sid == "s" else None)
    return _host(_podcast_controller=controller, _podcast_library=library)


def test_cast_posts_the_publishers_names_the_place_and_the_page(box: type[_Box]) -> None:
    share_listening.post_playing_episode(_cast())
    assert _texts(box) == [
        "Listening to Episode One, from The Show, at 1 minute 5 seconds\nhttps://show.example.com/"
    ]


def test_cast_gives_no_page_for_a_podcast_that_needs_a_sign_in(box: type[_Box]) -> None:
    share_listening.post_playing_episode(_cast(feed_username="me"))
    assert "http" not in _texts(box)[0]


def test_cast_with_nothing_in_the_player_says_so(box: type[_Box]) -> None:
    host = _cast()
    host._podcast_controller.state = SimpleNamespace(show_id=None, episode_guid=None)
    share_listening.post_playing_episode(host)
    assert box.opened == [] and host.said == [share_listening.NOTHING_PLAYING]


# -- QUILL Player --------------------------------------------------------------


def _player(title: str, path: Path | None = None, stream: dict[str, str] | None = None) -> Any:
    engine = SimpleNamespace(_mpv=SimpleNamespace(get_str=(stream or {}).get))
    return _host(
        _now_playing=SimpleNamespace(GetValue=lambda: title),
        _book_path=path,
        _player=SimpleNamespace(_engine=engine),
    )


def test_player_posts_the_files_own_tags(box: type[_Box], monkeypatch: Any) -> None:
    from quill.core.podcasts import local_tags

    tags = local_tags.Tags(title="Song", artist="Artist", album="Album", duration_seconds=1)
    monkeypatch.setattr(local_tags, "read_tags", lambda _path: tags)
    share_listening.post_playing_file(_player("track01", Path("C:/Private/track01.mp3")))
    assert _texts(box) == ["Listening to Song by Artist, from Album"]


def test_player_names_an_untagged_file_as_the_deck_does(box: type[_Box], tmp_path: Path) -> None:
    share_listening.post_playing_file(_player("My Book", tmp_path / "x.mp3"))
    assert _texts(box) == ["Listening to My Book"]


def test_player_names_a_streams_song_and_station(box: type[_Box]) -> None:
    stream = {
        "metadata/by-key/icy-name": "WXYZ",
        "metadata/by-key/icy-title": "Artist - Song",
    }
    share_listening.post_playing_file(_player("listen.mp3", stream=stream))
    assert _texts(box) == ["Listening to Song by Artist on WXYZ"]


@pytest.mark.parametrize("title", ["", "Nothing open."])
def test_player_with_nothing_open_says_so(box: type[_Box], title: str) -> None:
    host = _player(title)
    share_listening.post_playing_file(host)
    assert box.opened == [] and host.said == [share_listening.NOTHING_PLAYING]


# -- the shared half -----------------------------------------------------------


def test_safe_mode_opens_nothing(box: type[_Box]) -> None:
    host = _radio("Artist - Song")
    host._safe_mode = True
    share_listening.post_playing_station(host)
    assert box.opened == [] and host.said == ["Mastodon posting is disabled in Safe Mode."]


def test_the_outcome_is_said_only_when_it_was_posted(box: type[_Box]) -> None:
    host = _radio()
    share_listening.post_playing_station(host)
    assert host.said == []
    box.answer = wx.ID_OK
    share_listening.post_playing_station(host)
    assert host.said == ["Posted to Mastodon. https://social.example/1"]


def test_f7_reviews_the_post_with_the_familys_dictionary(
    box: type[_Box], monkeypatch: Any, quill_data_dir: Path
) -> None:
    from quill.ui import spell_review

    seen: list[Any] = []
    monkeypatch.setattr(
        spell_review, "review_textctrl", lambda _wx, _parent, ctrl, **kw: seen.append((ctrl, kw))
    )
    share_listening.post_playing_station(_radio())
    box.opened[0]["spell_review"]("the text box")
    assert seen[0][0] == "the text box" and seen[0][1]["settings"] is None


@pytest.mark.parametrize(
    ("module", "frame", "menu_title", "handler"),
    [
        ("quill.apps.player", "QuillMediaPlayerFrame", "Play", "post_playing_file"),
        ("quill.apps.podcasts", "PodcastsAppFrame", "Episode", "post_playing_episode"),
        ("quill.apps.radio", "RadioAppFrame", "Playback", "post_playing_station"),
    ],
)
def test_the_menu_row_runs_it_on_one_key_in_every_app(
    module: str,
    frame: str,
    menu_title: str,
    handler: str,
    quill_data_dir: Path,
    wx_session_app: Any,
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
) -> None:
    from tests.unit.docs._app_menu_bar import real_app_shell

    ran: list[Any] = []
    monkeypatch.setattr(share_listening, handler, ran.append)
    with real_app_shell(monkeypatch, request, module, frame) as app:
        bar = app.frame.GetMenuBar()
        menu = bar.GetMenu(bar.FindMenu(menu_title))
        items = list(menu.GetMenuItems())
        for item in items:  # Cast keeps it in Share and Send
            if item.GetSubMenu() is not None:
                items.extend(item.GetSubMenu().GetMenuItems())
        rows = [i for i in items if "to Mastodon" in i.GetItemLabelText()]
        assert [row.GetItemLabel().split("\t")[1] for row in rows] == ["Alt+Shift+X"]
        event = wx.CommandEvent(wx.wxEVT_MENU, rows[0].GetId())
        app.frame.GetEventHandler().ProcessEvent(event)
        assert ran == [app]


def test_no_other_command_in_cast_or_radio_claims_the_key() -> None:
    for app, command in (("cast", "podcasts.post_playing"), ("radio", "radio.post_playing")):
        keys = app_keymaps.APP_KEYMAPS[app]
        assert [c for c, key in keys.items() if key.lower() == "alt+shift+x"] == [command]
