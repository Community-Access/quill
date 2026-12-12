"""Drive Clips > Post with synthetic accounts, queued work and no live network."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event, get_ident
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core.mastodon import accounts, client, media
from quill.core.podcasts.clips import Clip
from quill.ui import mastodon_dialogs
from quill.ui.podcasts import chapter_list_open
from quill.ui.podcasts import clip_post_flow as flow
from quill.ui.podcasts.clips_window import ClipsWindow


@pytest.fixture
def clips(monkeypatch, tmp_path):
    ui = get_ident()
    queue, callbacks = [], []
    window = ClipsWindow.__new__(ClipsWindow)
    window.frame = Mock()
    window.frame.IsBeingDeleted.return_value = False
    window.frame.IsShown.return_value = window.frame.IsActive.return_value = True
    window._host = SimpleNamespace(frame=object(), _announce=Mock())
    window._source = SimpleNamespace(submit=lambda name, fn: queue.append(fn))
    window.job = None
    clip = Clip("c", "s", "e", "Clip", 0, 1000)
    window.selected = lambda: [clip]
    audio = tmp_path / "episode.mp3"
    audio.write_bytes(b"synthetic")
    pair = (
        SimpleNamespace(id="s", title="Podcast"),
        SimpleNamespace(guid="e", title="Episode", downloaded_path=audio, duration_seconds=10),
    )
    window._resolve = lambda _: pair
    account = SimpleNamespace(id="a", instance_url="https://example.invalid", scopes="write:media")
    monkeypatch.setattr(accounts, "list_accounts", lambda: [account])
    monkeypatch.setattr(accounts, "default_account_id", lambda: account.id)
    monkeypatch.setattr(accounts, "get_account", lambda _: account)
    monkeypatch.setattr(client, "_http_json", Mock(side_effect=AssertionError("no requests")))
    monkeypatch.setattr(accounts, "access_token_for", Mock(side_effect=AssertionError("no token")))
    monkeypatch.setattr(chapter_list_open, "_episode_cues", lambda *_: [])
    monkeypatch.setattr(wx, "CallAfter", lambda fn, *args: callbacks.append((fn, args)))
    monkeypatch.setattr(flow, "_ask", Mock(return_value=wx.ID_NO))
    dialog = Mock()
    dialog.return_value.show.return_value = wx.ID_CANCEL
    monkeypatch.setattr(mastodon_dialogs, "MastodonComposeDialog", dialog)

    def lookup(_):
        assert get_ident() != ui
        return media.MediaLimits(accepts_mp3=False)

    def limit(_):
        assert get_ident() != ui
        return 787

    monkeypatch.setattr(media, "media_limits", Mock(side_effect=lookup))
    monkeypatch.setattr(client, "instance_character_limit", Mock(side_effect=limit))

    def drain():
        assert get_ident() == ui
        while callbacks:
            fn, args = callbacks.pop(0)
            fn(*args)

    def run():
        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(queue.pop(0)).result(timeout=3)
        drain()

    return SimpleNamespace(
        window=window,
        clip=clip,
        account=account,
        dialog=dialog,
        queue=queue,
        run=run,
        drain=drain,
        ui=ui,
    )


def test_post_queues_both_lookups_then_opens_text_only_on_ui(clips):
    clips.window.post()
    media.media_limits.assert_not_called()
    client.instance_character_limit.assert_not_called()
    clips.dialog.assert_not_called()
    clips.run()
    media.media_limits.assert_called_once()
    client.instance_character_limit.assert_called_once()
    clips.dialog.assert_called_once()
    assert clips.dialog.call_args.args[0] is clips.window.frame
    assert clips.dialog.call_args.kwargs["initial_character_limit"] == 787
    assert clips.dialog.call_args.kwargs["media_path"] is None
    accounts.access_token_for.assert_not_called()


def test_words_only_skips_media_and_uses_default_on_offline_server(clips):
    clips.account.scopes = ""
    client.instance_character_limit.side_effect = client.MastodonError("offline")
    clips.window.post()
    client.instance_character_limit.assert_not_called()
    clips.run()
    media.media_limits.assert_not_called()
    assert (
        clips.dialog.call_args.kwargs["initial_character_limit"] == client.DEFAULT_CHARACTER_LIMIT
    )


def test_slow_lookup_can_be_dismissed_even_if_peer_reopens(clips):
    entered, release = Event(), Event()

    def wait(_):
        assert get_ident() != clips.ui
        entered.set()
        assert release.wait(3)
        return media.MediaLimits()

    media.media_limits.side_effect = wait
    clips.window.post()
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(clips.queue.pop(0))
        try:
            assert entered.wait(2)
            event = Mock()
            event.IsShown.return_value = False
            clips.window.frame.Bind.call_args.args[1](event)
            event.Skip.assert_called_once()
            assert not future.done()
        finally:
            release.set()
        future.result(timeout=3)
    clips.drain()
    client.instance_character_limit.assert_not_called()
    clips.dialog.assert_not_called()
    assert clips.window.job is None


@pytest.mark.parametrize(
    "change", ["shutdown", "deleted", "background", "selection", "edit", "cancel"]
)
def test_stale_result_cannot_open_a_dialog_or_start_a_cut(clips, change):
    w = clips.window
    w.post()
    if change == "shutdown":
        w._host._cast_closing = True
    elif change == "deleted":
        w.frame.IsBeingDeleted.return_value = True
    elif change == "background":
        w.frame.IsActive.return_value = False
    elif change == "selection":
        w.selected = lambda: []
    elif change == "edit":
        clips.clip.start_ms = 300
    else:
        w.job.cancel.set()
    clips.run()
    clips.dialog.assert_not_called()
    assert not clips.queue


def test_hide_while_cutting_discards_output_and_never_steals_focus(clips, monkeypatch):
    media.media_limits.side_effect = None
    media.media_limits.return_value = media.MediaLimits()

    def cut(_audio, target, *args, **kwargs):
        target.write_bytes(b"clip")
        return target

    monkeypatch.setattr(flow.ca, "cut_chapter", Mock(side_effect=cut))
    clips.window.post()
    clips.run()
    assert len(clips.queue) == 1
    clips.window.frame.IsShown.return_value = False
    clips.run()
    clips.dialog.assert_not_called()
    assert not flow.ca.cut_chapter.call_args.args[1].parent.exists()


def test_multiple_posts_bind_one_hide_handler_and_only_one_job(clips):
    clips.window.post()
    clips.window.post()
    assert len(clips.queue) == 1
    clips.run()
    clips.window.post()
    clips.run()
    assert clips.window.frame.Bind.call_count == 1
    assert clips.dialog.call_count == 2


def test_audio_stays_private_until_compose_and_cleanup_follows_cancel(clips, monkeypatch):
    media.media_limits.side_effect = None
    media.media_limits.return_value = media.MediaLimits()

    def cut(_audio, target, *args, **kwargs):
        target.write_bytes(b"clip")
        return target

    def cancel():
        assert get_ident() == clips.ui
        assert clips.dialog.call_args.kwargs["media_path"].read_bytes() == b"clip"
        return wx.ID_CANCEL

    clips.dialog.return_value.show.side_effect = cancel
    monkeypatch.setattr(flow.ca, "cut_chapter", cut)
    clips.window.post()
    clips.run()
    clips.dialog.assert_not_called()
    clips.run()
    clips.dialog.return_value.show.assert_called_once()
    assert not clips.dialog.call_args.kwargs["media_path"].parent.exists()
    accounts.access_token_for.assert_not_called()


def test_account_removed_while_checking_does_not_open_composer(clips, monkeypatch):
    clips.window.post()
    monkeypatch.setattr(accounts, "get_account", lambda _: None)
    clips.run()
    clips.dialog.assert_not_called()


def test_compose_uses_supplied_limit_without_another_ui_lookup(monkeypatch):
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
        monkeypatch.setattr(wx, name, Mock())
    wx.TextCtrl.return_value.GetValue.return_value = "Hello"
    monkeypatch.setattr(mastodon_dialogs, "dip_size", lambda _, x, y: (x, y))
    monkeypatch.setattr(mastodon_dialogs, "apply_modal_ids", Mock())
    monkeypatch.setattr(
        client, "instance_character_limit", Mock(side_effect=AssertionError("UI lookup"))
    )
    dialog = mastodon_dialogs.MastodonComposeDialog(
        object(),
        initial_text="Hello",
        accounts=[SimpleNamespace(id="a", display_name="Test")],
        default_account_id="a",
        initial_character_limit=787,
    )
    assert dialog._character_limit == 787
    client.instance_character_limit.assert_not_called()
    dialog._text.SetFocus.assert_called_once()
