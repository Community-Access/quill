"""Drive both preview entry points and Cast teardown with a controlled playback clock."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.core.podcasts import clips
from quill.ui.podcasts import clip_host, close_tasks
from quill.ui.podcasts.clip_editor_dialog import ClipEditorDialog
from quill.ui.podcasts.player_controller import PodcastPlayerState


@pytest.fixture
def host(monkeypatch):
    timer = Mock()
    monkeypatch.setattr(wx, "Timer", lambda: timer)
    controller = Mock()
    controller.state = SimpleNamespace(
        show_id="s", episode_guid="e", state=PodcastPlayerState.PLAYING
    )
    controller.position_ms.return_value = 5000
    controller.length_ms.return_value = 10000
    controller.is_playing.return_value = True
    episode = SimpleNamespace(guid="e")
    show = SimpleNamespace(id="s", find_episode=lambda _: episode)
    return SimpleNamespace(
        _podcast_controller=controller,
        _podcast_library=SimpleNamespace(find_show=lambda _: show),
        _announce=Mock(),
        _clip_preview=None,
        timer=timer,
        clip=clips.Clip("id", "s", "e", "Ending", 9800, 10000),
    )


@pytest.mark.parametrize("editor", [True, False])
def test_play_start_near_end_stops_at_duration_even_inside_minimum_range(host, editor):
    ctx = clip_host.context(host)
    if editor:
        ClipEditorDialog._play_edge(SimpleNamespace(_ctx=ctx, clip=host.clip), "start")
    else:
        clip_host._marks(ctx).start_ms = host.clip.start_ms
        clip_host.play_edge(host, "start")
    running = host._clip_preview
    assert running.render.end_ms == 10000
    host._podcast_controller.position_ms.return_value = 10000
    running._tick(None)
    host.timer.Stop.assert_called_once()
    host.timer.Unbind.assert_called_once_with(wx.EVT_TIMER, handler=running._tick)
    assert host._clip_preview is None
    host._podcast_controller.seek.assert_called_with(5000)


@pytest.mark.parametrize("terminal", ["ended", "changed", "error", "controller"])
def test_ended_or_replaced_episode_cannot_be_sought_or_paused_by_preview(host, terminal):
    controller = host._podcast_controller
    controller.length_ms.return_value = 0
    clip_host.preview(host, host.clip, loop=True)
    running = host._clip_preview
    if terminal == "ended":
        controller.state.show_id = controller.state.episode_guid = None
        controller.state.state = PodcastPlayerState.STOPPED
        controller.position_ms.return_value = 0
    elif terminal == "changed":
        controller.state.episode_guid = "next"
        controller.position_ms.return_value = 20000
    elif terminal == "error":
        controller.state.state = PodcastPlayerState.ERROR
    else:
        host._podcast_controller = Mock()
    controller.seek.reset_mock()
    running._tick(None)
    controller.seek.assert_not_called()
    controller.toggle_play_pause.assert_not_called()
    host.timer.Stop.assert_called_once()
    assert host._clip_preview is None


def test_queued_tick_after_stop_cannot_clear_or_move_new_preview(host):
    clip_host.preview(host, host.clip)
    old = host._clip_preview
    clip_host.stop_preview(host)
    clip_host.preview(host, host.clip)
    current = host._clip_preview
    controller = host._podcast_controller
    controller.position_ms.return_value = 30000
    controller.seek.reset_mock()
    old._tick(None)
    controller.seek.assert_not_called()
    assert host._clip_preview is current


def test_still_loading_does_not_end_preview_and_loop_restarts(host):
    controller = host._podcast_controller
    clip_host.preview(host, host.clip, loop=True)
    running = host._clip_preview
    controller.state.state = PodcastPlayerState.LOADING
    controller.is_playing.return_value = False
    running._tick(None)
    host.timer.Stop.assert_not_called()
    controller.state.state = PodcastPlayerState.PLAYING
    controller.position_ms.return_value = 10000
    running._tick(None)
    controller.seek.assert_called_with(running.render.start_ms)
    assert host._clip_preview is running


@pytest.mark.parametrize("forced", [False, True])
def test_cast_close_releases_timer_before_shutting_down_player(host, monkeypatch, forced):
    clip_host.preview(host, host.clip)
    running = host._clip_preview
    controller = host._podcast_controller
    controller.seek.reset_mock()
    order = []
    host.timer.Stop.side_effect = lambda: order.append("timer")
    controller.shutdown.side_effect = lambda: order.append("player")
    host._wx = SimpleNamespace(Timer=type("Timer", (), {}), GetTopLevelWindows=lambda: [])
    for name in (
        "_podcast_flush_stats",
        "_stamp_last_seen",
        "_unregister_media_keys",
        "_unregister_global_hotkeys",
        "_remove_tray_icon",
    ):
        setattr(host, name, Mock())
    host._task_manager = Mock()
    monkeypatch.setattr(close_tasks, "start_final_writes", Mock())
    monkeypatch.setattr(close_tasks, "pending_for", lambda _: False)
    monkeypatch.setattr(close_tasks, "cancel_preparations", Mock())
    monkeypatch.setattr("quill.ui.podcasts.feed_refresh.shutdown_feed_checks", Mock())
    host._wx.CallLater = Mock()
    assert close_tasks.begin(host, forced=forced) is forced
    if not forced:
        for _ in range(30):
            close_tasks.advance_close(host)
            if "player" in order:
                break
    assert order == ["timer", "player"]
    assert host._clip_preview is None
    controller.position_ms.return_value = 20000
    running._tick(None)
    controller.seek.assert_not_called()
    controller.toggle_play_pause.assert_not_called()


def test_no_timer_or_seek_for_empty_tail(host):
    ctx = clip_host.context(host)
    clip_host._marks(ctx).start_ms = 10000
    clip_host.play_edge(host, "start")
    host.timer.Start.assert_not_called()
    host._podcast_controller.seek.assert_not_called()
    assert host._clip_preview is None


def test_refused_timer_start_releases_preview_and_restores_position(host):
    host.timer.Start.return_value = False
    clip_host.preview(host, host.clip)
    assert host._clip_preview is None
    host.timer.Unbind.assert_called_once()
    host._podcast_controller.seek.assert_called_with(5000)


def test_failed_initial_seek_releases_timer(host):
    host._podcast_controller.seek.side_effect = RuntimeError("unavailable")
    with pytest.raises(RuntimeError):
        clip_host.preview(host, host.clip)
    assert host._clip_preview is None
    host.timer.Unbind.assert_called_once()
