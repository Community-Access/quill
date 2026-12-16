"""Only synthetic Cast state and mocked Mastodon accounts, publishing and server limits."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, Mock

import pytest
import wx

from quill.apps.player_sharing import review_share, stream_tags
from quill.core.mastodon import accounts, client
from quill.core.media.player_sharing import SHARE, episode_draft
from quill.core.podcasts import share_links
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.subscriptions import PodcastLibrary, save_library
from quill.ui.media import player_post
from tests.unit.apps.test_player_commands import host as host
from tests.unit.apps.test_player_effects import music as music
from tests.unit.apps.test_player_plugins import _finish
from tests.unit.apps.test_player_plugins import plugins as plugins
from tests.unit.apps.test_player_resume_policy import listener as listener
from tests.unit.apps.test_player_sound import listening as listening

FEED = "https://news.example.org/feed.xml"
SONG = "https://media.example.org/story.mp3"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    # Never consult a profile, token store or live server, even on a failing test.
    for module, name in [
        (accounts, "list_accounts"),
        (accounts, "default_account_id"),
        (accounts, "access_token_for"),
        (client, "instance_character_limit"),
        (client, "post_status"),
    ]:
        monkeypatch.setattr(module, name, Mock(side_effect=AssertionError(name)))


def _cast(folder, path, feed=FEED, user="", guid="ep-9"):
    episode = PodcastEpisode(guid, "Story", SONG, downloaded_path=path)
    show = PodcastShow("test", "Show", feed_url=feed, feed_username=user, episodes=[episode])
    save_library(folder, PodcastLibrary(shows=[show]))


@pytest.mark.parametrize(
    "feed,user,guid",
    [
        (FEED + "?key=secret", "", "x"),
        (FEED, "private", "x"),
        ("https://news.example.org/private/abc", "", "x"),
        (FEED, "", "https://media.example.org/?key=test"),
        ("https://user@news.example.org/show", "", "x"),
        (FEED, "", "local/file"),
    ],
)
def test_no_private_links(quill_data_dir, feed, user, guid):
    _cast(quill_data_dir, "sample.mp3", feed, user, guid)
    draft = episode_draft(SONG, 12345, quill_data_dir)
    assert draft and draft.title == "Story"
    assert draft.link == draft.feed == ""
    assert episode_draft("other.mp3", 12345, quill_data_dir) is None


def test_exact_download_and_web_match(quill_data_dir):
    _cast(quill_data_dir, "sample.mp3")
    draft = episode_draft(SONG, 12345, quill_data_dir)
    assert draft == episode_draft("sample.mp3", 12345, quill_data_dir)
    parsed = share_links.parse_link(draft.link)
    assert (parsed.feed_url, parsed.guid, parsed.position_ms) == (FEED, "ep-9", 12000)


@pytest.fixture
def review(plugins, monkeypatch):
    app = plugins
    _finish(app)
    app.frame = Mock()
    app._show_message_box = Mock(return_value=wx.NO)
    app._now_playing.GetValue.return_value = "Artist"
    for name in ("YES", "NO", "NO_DEFAULT", "CANCEL", "YES_NO", "ICON_QUESTION", "ID_OK"):
        setattr(app._wx, name, getattr(wx, name))
    app.post = MagicMock()
    app.post.return_value.show.return_value = wx.ID_CANCEL
    monkeypatch.setattr(player_post, "PlayerPostDialog", app.post)
    monkeypatch.setattr(accounts, "list_accounts", Mock(return_value=["First", "Second"]))
    monkeypatch.setattr(accounts, "default_account_id", Mock(return_value="one"))
    return app


@pytest.mark.parametrize("decision", [wx.YES, wx.NO, wx.CANCEL])
def test_actual_share_command_and_worker(review, quill_data_dir, decision):
    app = review
    _cast(quill_data_dir, app._sound_path())
    app._player.playhead_ms = lambda: 12500
    app._show_message_box.return_value = decision
    capture = Mock(wraps=app._app_host.run_player_entry)
    app._app_host.run_player_entry = capture
    app.commands.run(SHARE)
    _finish(app)
    assert FEED not in str(capture.call_args) and "ep-9" not in str(capture.call_args)
    assert app._show_message_box.call_args.args[2] & wx.NO_DEFAULT
    if decision == wx.CANCEL:
        app.post.assert_not_called()
    else:
        text = app.post.call_args.kwargs["initial_text"]
        assert "Show, Story" in text and "12 seconds" in text
        assert ("quill-cast://" in text) == (decision == wx.YES)
        assert app.post.call_args.kwargs["accounts"] == ["First", "Second"]
        app.post.return_value.dialog.Destroy.assert_called_once()
    client.post_status.assert_not_called()


def test_no_accounts_and_safe_mode(review):
    app = review
    app._safe_mode = True
    review_share(app, "A title", None)
    accounts.list_accounts.assert_not_called()
    app._safe_mode = False
    accounts.list_accounts.return_value = []
    review_share(app, "A title", None)
    app._show_message_box.assert_called_once()
    app.post.assert_not_called()


def test_song_station_and_changed_item(review, monkeypatch):
    app = review
    data = {"title": "Song", "artist": "Band", "station": "Local station"}
    monkeypatch.setattr("quill.apps.player_tools.track_details", lambda *_: data)
    app.commands.run(SHARE)
    _finish(app)
    text = app.post.call_args.kwargs["initial_text"]
    assert "Band" in text and "Song" in text and "Local station" in text
    app.commands.run(SHARE)
    old = app._player.item
    app._player.item = SimpleNamespace(path="another.mp3")
    _finish(app)
    assert app.post.call_count == 1
    app._player.item = old


def test_icy_tags_from_current_engine():
    player = Mock()
    player._engine._mpv.get_str.side_effect = {
        "metadata/by-key/icy-name": "Station",
        "metadata/by-key/icy-title": "Jazz",
        "metadata/by-key/artist": "https://private.invalid",
    }.get
    assert stream_tags(player) == {"station": "Station", "title": "Jazz"}


def test_shared_send_path_uses_edited_words_and_selected_account(monkeypatch):
    dialog = player_post.PlayerPostDialog.__new__(player_post.PlayerPostDialog)
    dialog._wx = MagicMock()
    dialog._text = Mock()
    dialog._text.GetValue.return_value = "Edited words"
    dialog._count = Mock()
    dialog._refresh_character_limit()
    client.instance_character_limit.assert_not_called()
    account = accounts.MastodonAccount("two", "Two", "https://two.example.org", "@two", "client")
    dialog._accounts = [None, account]
    dialog._account_choice = Mock()
    dialog._account_choice.GetSelection.return_value = 1
    dialog._visibility = Mock()
    dialog._visibility.GetSelection.return_value = 0
    dialog._language = Mock()
    dialog._language.GetSelection.return_value = 0
    dialog._media_path = None
    dialog.dialog = Mock()
    monkeypatch.setattr(accounts, "access_token_for", Mock(return_value="mock-only"))
    monkeypatch.setattr(client, "post_status", Mock(return_value="mock-receipt"))
    accounts.access_token_for.assert_not_called()
    client.post_status.assert_not_called()
    dialog._on_post(None)
    accounts.access_token_for.assert_called_once_with("two")
    client.post_status.assert_called_once_with(
        account.instance_url, "mock-only", "Edited words", client.VISIBILITIES[0][0], language=None
    )
    assert dialog.posted_url == "mock-receipt"


def test_draft_opens_and_changes_account_offline_with_cancel_default(monkeypatch):
    from quill.ui import mastodon_dialogs

    send, cancel = Mock(), Mock()
    for name in (
        "Dialog",
        "BoxSizer",
        "StaticText",
        "Choice",
        "TextCtrl",
        "Button",
        "StdDialogButtonSizer",
        "NewIdRef",
        "AcceleratorTable",
        "AcceleratorEntry",
    ):
        monkeypatch.setattr(wx, name, MagicMock())
    wx.Dialog.return_value.FindWindow.side_effect = {
        wx.ID_OK: send,
        wx.ID_CANCEL: cancel,
    }.__getitem__
    wx.TextCtrl.return_value.GetValue.return_value = "My words"
    monkeypatch.setattr(mastodon_dialogs, "dip_size", Mock())
    monkeypatch.setattr(mastodon_dialogs, "apply_modal_ids", Mock())
    dialog = player_post.PlayerPostDialog(
        Mock(),
        initial_text="My words",
        accounts=[
            accounts.MastodonAccount("two", "Two", "https://two.example.org", "@two", "client")
        ],
        default_account_id="two",
    )
    cancel.SetDefault.assert_called_once()
    send.SetName.assert_called_once_with("Send")
    dialog._text.SetFocus.assert_called_once()
    dialog._refresh_character_limit()
    client.instance_character_limit.assert_not_called()
    accounts.access_token_for.assert_not_called()
    client.post_status.assert_not_called()
