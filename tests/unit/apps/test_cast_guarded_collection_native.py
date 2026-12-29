"""Native Windows entry, accessibility and guarded local playback (offline)."""

from __future__ import annotations

import os
import sys
from time import monotonic
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

native_display = pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="Native wx display is required",
)


def _capture_engine(calls):
    class Engine:
        def __init__(self, on_loaded):
            self.on_loaded = on_loaded
            self.playing = False

        def load(self, source):
            calls.append(("load", source))
            self.on_loaded(10000)
            return True

        def play(self):
            calls.append(("play", None))
            self.playing = True

        def pause(self):
            self.playing = False

        def close(self):
            calls.append(("close", None))
            self.playing = False

        def terminate(self):
            self.playing = False

        def position_ms(self):
            return 1234

        def length_ms(self):
            return 10000

        def is_playing(self):
            return self.playing

        def set_volume(self, value):
            calls.append(("volume", value))

        def set_rate(self, _value):
            pass

        def seek(self, _ms, *, resume=None):
            if resume:
                self.play()

    def engine(
        _parent, *, on_loaded, on_finished, on_error, audio_device="", adaptive_stream_refill=False
    ):
        assert callable(on_finished) and callable(on_error)
        assert adaptive_stream_refill
        calls.append(("device", audio_device))
        return Engine(on_loaded)

    return engine


def test_guarded_player_factory_contract_without_display(monkeypatch, tmp_path):
    """Run the real controller constructor and transport against the native fixture's fake."""
    import wx

    from quill.core.podcasts.public_collection_feed import verified_audio
    from quill.ui import surface_lifetime
    from quill.ui.podcasts import player_controller
    from quill.ui.podcasts.collection_episodes_dialog import CollectionEpisodesDialog

    calls = []
    monkeypatch.setattr(player_controller, "create_engine", _capture_engine(calls))
    monkeypatch.setattr(wx, "Timer", Mock())
    monkeypatch.setattr(surface_lifetime, "stop_timer_on_destroy", Mock())
    wrapper = CollectionEpisodesDialog.__new__(CollectionEpisodesDialog)
    wrapper.dialog = Mock()
    wrapper.host = SimpleNamespace(
        _podcast_controller=SimpleNamespace(
            stop=Mock(), output_device=lambda: "synthetic-device", muted=True, _pre_mute_volume=31
        )
    )
    wrapper.session = SimpleNamespace(
        active=True, play_token=object(), say=Mock(), checkpoint=Mock()
    )
    wrapper._level = None
    wrapper._muted = False
    player = wrapper._create_player(wrapper.session.play_token)
    path = tmp_path / "verified.mp3"
    try:
        path.write_bytes((b"\xff\xfb\x90\x00" + b"\0" * 413) * 4)
        assert verified_audio(path)
        player.play_episode(
            show_id="show", episode_guid="episode", title="Episode", source=str(path)
        )
        assert ("load", str(path)) in calls
        assert ("device", "synthetic-device") in calls
        assert ("volume", 0) in calls[: calls.index(("play", None))]
        assert player.state.state is player_controller.PodcastPlayerState.PLAYING
    finally:
        player.shutdown()
    assert ("close", None) in calls
    wrapper.session.checkpoint.assert_called_with("show", "episode", 1234)


@pytest.mark.machine_global
@native_display
def test_native_collections_action_and_keyboard_local_play_stop(
    quill_data_dir,
    wx_app,
    quiet_cast_startup,
    close_cast,
    monkeypatch,
):
    import wx

    from quill.apps.podcasts import PodcastsAppFrame
    from quill.core.podcasts import public_collection_download
    from quill.core.podcasts import public_collection_library as store
    from quill.core.podcasts.feed_reader import parse_feed
    from quill.core.podcasts.models import PodcastShow
    from quill.core.podcasts.subscriptions import PodcastLibrary, save_library
    from quill.ui import dialog_contract
    from quill.ui.podcasts import collection_membership as membership
    from quill.ui.podcasts import collection_tree as tree
    from quill.ui.podcasts import followed_collection_commands as commands
    from quill.ui.podcasts import player_controller

    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", True)
    from quill.core.podcasts import public_collection_release

    assert not public_collection_release.follow_enabled()
    ordinary = PodcastLibrary(
        shows=[PodcastShow("ordinary", "Ordinary", feed_url="https://ordinary.example/feed.xml")]
    )
    save_library(quill_data_dir, ordinary)
    info = parse_feed(b"""<rss version='2.0'><channel><title>Guarded Show</title>
    <item><title>Episode</title><guid>one</guid>
    <enclosure url='https://example.org/audio.mp3' type='audio/mpeg'/></item>
    </channel></rss>""")
    show = store.prepare(
        "https://example.org/feed.xml",
        "Guarded",
        info,
        collection_url="https://example.org/collection.opml",
    )
    store.follow_many(quill_data_dir, store.load(quill_data_dir), (show,))
    monkeypatch.setattr(PodcastsAppFrame, "_announce", lambda *_a, **_kw: None)
    previous_loop = wx.EventLoop.GetActive()
    loop = wx.GUIEventLoop()
    wx.EventLoop.SetActive(loop)
    frame = PodcastsAppFrame()
    try:

        def pump_until(predicate):
            deadline = monotonic() + 5
            app = wx.GetApp()
            timer = wx.PyTimer(
                lambda: app.ExitMainLoop() if predicate() or monotonic() >= deadline else None
            )
            timer.Start(10)
            try:
                app.MainLoop()
            finally:
                timer.Stop()
            assert predicate()

        frame._cast_collection_registry = ()  # no provider calls; retained membership still opens
        frame.show_place("podcasts", focus=False)
        frame._reload_library_tree()
        key = (tree.ACTION, "my:collections")
        pump_until(
            lambda: (
                key in getattr(frame, "_cast_tree_items", {})
                and not getattr(frame, "_podcast_library_loading", False)
            )
        )
        native_tree = frame._shows_tree
        item = frame._cast_tree_items[key]
        assert native_tree.GetItemData(native_tree.GetItemParent(item)) == tree.ROOT_KEY
        native_tree.SelectItem(item)
        before = (quill_data_dir / "podcasts_library.json").read_bytes()
        save_shared = Mock(wraps=frame._save_podcast_library)
        monkeypatch.setattr(frame, "_save_podcast_library", save_shared)
        monkeypatch.setattr(
            commands,
            "_choose",
            lambda _h, title, _question, labels: (
                0 if title == "My Collection Podcasts" and "Guarded Show" in labels[0] else None
            ),
        )

        # A real native window/controller using a fake audio transport only.
        # No audio device is used, and no network download is made.
        calls, pending = [], []

        monkeypatch.setattr(player_controller, "create_engine", _capture_engine(calls))
        frame._podcast_controller._output_device = "synthetic-device"
        frame._podcast_controller._volume_percent = 0
        frame._podcast_controller._pre_mute_volume = 31
        frame._podcast_controller._muted = True
        original_submit = frame._task_manager.submit

        def submit(label, work, **opts):
            if label == "guarded-collection-download":
                pending.append((work, opts))
                return None
            return original_submit(label, work, **opts)

        monkeypatch.setattr(frame._task_manager, "submit", submit)

        path = store.download_path(quill_data_dir, show, show.episodes[0])

        def download(url, destination, **kwargs):
            assert url == show.episodes[0].audio_url and destination == path
            assert not kwargs["cancel_event"].is_set()
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_bytes((b"\xff\xfb\x90\x00" + b"\0" * 413) * 4)
            return "completed"

        monkeypatch.setattr(public_collection_download, "download_public_mp3", download)
        original_modal = dialog_contract.show_modal_dialog
        failures = []

        def all_children(window):
            for child in window.GetChildren():
                yield child
                yield from all_children(child)

        def modal(dialog, title, **kwargs):
            if title != "Collection Podcast Episodes":
                return original_modal(dialog, title, **kwargs)

            def exercise():
                try:
                    wrapper = frame._guarded_collection_dialog
                    assert wrapper.episodes.GetName() == "Collection episodes"
                    assert wrapper.notes.GetName() == "Selected episode information"
                    assert wrapper.episodes.GetHelpText() and wrapper.notes.GetHelpText()
                    assert dialog.GetEscapeId() == wx.ID_CANCEL
                    assert getattr(dialog, "_quill_f1_help_bound", False)
                    buttons = [
                        child for child in all_children(dialog) if isinstance(child, wx.Button)
                    ]
                    assert all(button.GetHelpText() for button in buttons)
                    assert len({
                        button.GetLabel().split("&", 1)[1][0].lower() for button in buttons
                    }) == len(buttons)
                    wrapper.episodes.SetSelection(0)
                    keyboard = wx.KeyEvent(wx.EVT_KEY_DOWN.typeId)
                    keyboard.SetKeyCode(wx.WXK_RETURN)
                    keyboard.SetEventObject(wrapper.episodes)
                    wrapper.episodes.GetEventHandler().ProcessEvent(keyboard)
                    assert len(pending) == 1 and not calls
                    work, opts = pending.pop()
                    opts["on_success"]("op", work())
                    assert ("load", str(path)) in calls, wrapper.status.GetLabel()
                    assert ("device", "synthetic-device") in calls
                    assert ("volume", 0) in calls[: calls.index(("play", None))]
                    stop = next(button for button in buttons if button.GetLabel() == "&Stop")
                    event = wx.CommandEvent(wx.EVT_BUTTON.typeId, stop.GetId())
                    event.SetEventObject(stop)
                    stop.GetEventHandler().ProcessEvent(event)
                    assert wrapper.session.player is None
                    assert ("close", None) in calls
                    assert (
                        store.load(quill_data_dir).find_show(show.id).episodes[0].position_ms
                        == 1234
                    )
                except BaseException as error:
                    failures.append(error)
                finally:
                    dialog.EndModal(wx.ID_CANCEL)

            wx.CallAfter(exercise)
            return original_modal(dialog, title, **kwargs)

        monkeypatch.setattr(dialog_contract, "show_modal_dialog", modal)
        # Native tree selection + the application's Enter activation handler.
        frame._on_library_activated(SimpleNamespace(Skip=lambda: None))
        assert not failures, failures
        assert frame._guarded_collection_dialog is None
        assert (quill_data_dir / "podcasts_library.json").read_bytes() == before
        save_shared.assert_not_called()
    finally:
        dialog_contract.set_transition_announcement_policy(None)
        try:
            assert close_cast(frame, loop=loop)
        finally:
            wx.EventLoop.SetActive(previous_loop)


@pytest.mark.machine_global
@native_display
def test_native_local_collection_queue_keyboard_selection(quill_data_dir, wx_app, monkeypatch):
    from types import SimpleNamespace

    import wx

    from quill.core.podcasts import public_collection_library as store
    from quill.core.podcasts import public_collection_queue as queue
    from quill.core.podcasts.feed_reader import parse_feed
    from quill.ui import dialog_contract
    from quill.ui.podcasts import collection_membership as membership
    from quill.ui.podcasts.collection_queue_dialog import CollectionQueueDialog

    monkeypatch.setattr(membership, "SIDECAR_MEMBERSHIP_ENABLED", True)
    info = parse_feed(b"""<rss version='2.0'><channel><title>Guarded Queue</title>
    <item><title>Local Episode</title><guid>one</guid>
    <enclosure url='https://example.org/queue.mp3' type='audio/mpeg'/></item></channel></rss>""")
    show = store.prepare(
        "https://example.org/queue.xml",
        "Local",
        info,
        collection_url="https://example.org/list.opml",
    )
    store.follow_many(quill_data_dir, store.load(quill_data_dir), (show,))
    episode = show.episodes[0]
    path = store.download_path(quill_data_dir, show, episode)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((b"\xff\xfb\x90\x00" + b"\0" * 413) * 4)
    saved = queue.add_local(quill_data_dir, queue.load(quill_data_dir), show.id, episode.guid)
    frame = wx.Frame(None)
    host = SimpleNamespace(frame=frame, _announce=lambda _msg: None, _safe_mode=False)
    wrapper = CollectionQueueDialog(host)
    original = dialog_contract.show_modal_dialog
    errors = []

    def modal(dialog, title, **kwargs):
        def exercise():
            try:
                assert wrapper.episodes.GetName() == "Local collection queue episodes"
                assert wrapper.episodes.GetHelpText() and dialog.GetEscapeId() == wx.ID_CANCEL
                wrapper.episodes.SetSelection(0)
                event = wx.KeyEvent(wx.EVT_KEY_DOWN.typeId)
                event.SetKeyCode(wx.WXK_RETURN)
                event.SetEventObject(wrapper.episodes)
                wrapper.episodes.GetEventHandler().ProcessEvent(event)
            except BaseException as error:
                errors.append(error)
                dialog.EndModal(wx.ID_CANCEL)

        wx.CallAfter(exercise)
        return original(dialog, title, **kwargs)

    monkeypatch.setattr(dialog_contract, "show_modal_dialog", modal)
    try:
        assert wrapper.show() == saved.entries[0]
        assert not errors, errors
        assert queue.load(quill_data_dir) == saved  # selection alone never consumes the row
    finally:
        frame.Destroy()
