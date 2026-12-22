"""Closing Cast or QUILL with an episode playing or paused syncs Listening Places once."""

from __future__ import annotations

import threading
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.core.sync import places_config
from quill.core.sync import places_interchange as interchange
from quill.ui import sync_places_command as command
from quill.ui.main_frame_podcasts import PodcastsMixin
from quill.ui.podcasts import close_tasks
from quill.ui.podcasts.player_controller import PodcastPlayerState


def _config(tmp_path, *, sync_on_stop=True):
    return places_config.PlacesConfig(
        enabled=True,
        sync_on_stop=sync_on_stop,
        remote_dir=str(tmp_path),
        interchange=True,
        encrypted=False,
        device_id="fake",
    )


@pytest.fixture
def calls(monkeypatch, tmp_path):
    seen: list[str] = []
    monkeypatch.setattr(command, "load_config", lambda _h: _config(tmp_path))
    monkeypatch.setattr(command, "load_phrase", lambda: "")
    monkeypatch.setattr(command, "app_data_dir", lambda: tmp_path)
    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)

    def fake(**_kwargs):
        seen.append("sync")
        return interchange.InterchangeReport()

    monkeypatch.setattr(interchange, "sync_interchange", fake)
    return seen


def _cast_host(player_state, monkeypatch, *, safe_mode=False):
    controller = Mock()
    controller.state = SimpleNamespace(state=player_state)
    host = SimpleNamespace(
        _podcast_controller=controller,
        _announce=Mock(),
        _safe_mode=safe_mode,
        _task_manager=Mock(),
        _wx=SimpleNamespace(Timer=type("Timer", (), {}), GetTopLevelWindows=lambda: []),
        frame=Mock(),
    )
    host._wx.CallLater = Mock()
    for name in (
        "_podcast_flush_stats",
        "_stamp_last_seen",
        "_unregister_media_keys",
        "_unregister_global_hotkeys",
        "_remove_tray_icon",
    ):
        setattr(host, name, Mock())
    monkeypatch.setattr(close_tasks, "start_final_writes", Mock())
    monkeypatch.setattr(close_tasks, "pending_for", lambda _h: False)
    monkeypatch.setattr(close_tasks, "cancel_preparations", Mock())
    monkeypatch.setattr("quill.ui.podcasts.feed_refresh.shutdown_feed_checks", Mock())
    return host


def _close_cast(host, *, wait=5.0):
    """Run Cast's close the way the event loop does: begin, every step, then poll."""
    assert close_tasks.begin(host) is False
    for _ in range(100):
        if host._cast_close_steps is None:
            break
        close_tasks.advance_close(host)
    host._cast_close_task = host._podcast_save_task = None
    if getattr(host, "_cast_shutdown_finished", False):
        return True  # advance_close's own final poll already finished the close
    end = time.monotonic() + wait
    while time.monotonic() < end:
        close_tasks.poll(host)
        if getattr(host, "_cast_shutdown_finished", False):
            return True
        time.sleep(0.01)
    return False


@pytest.mark.parametrize("state", [PodcastPlayerState.PAUSED, PodcastPlayerState.PLAYING])
def test_cast_close_while_paused_or_playing_syncs_once(state, calls, monkeypatch):
    host = _cast_host(state, monkeypatch)
    assert _close_cast(host)
    assert calls == ["sync"]
    # The only words are the close's own; the sync adds none (GATE-13, braille).
    host._announce.assert_called_once()
    assert "Closing Cast" in host._announce.call_args.args[0]
    host.frame.Close.assert_called_once()


def test_cast_close_when_already_stopped_does_not_sync(calls, monkeypatch):
    host = _cast_host(PodcastPlayerState.STOPPED, monkeypatch)
    assert _close_cast(host)
    assert calls == []


def test_cast_close_with_the_setting_off_does_not_sync(calls, monkeypatch, tmp_path):
    monkeypatch.setattr(command, "load_config", lambda _h: _config(tmp_path, sync_on_stop=False))
    host = _cast_host(PodcastPlayerState.PAUSED, monkeypatch)
    assert _close_cast(host)
    assert calls == []


def test_cast_close_in_safe_mode_does_not_sync(calls, monkeypatch):
    host = _cast_host(PodcastPlayerState.PAUSED, monkeypatch, safe_mode=True)
    assert _close_cast(host)
    assert calls == []


def test_cast_close_env_safe_mode_does_not_sync(calls, monkeypatch):
    monkeypatch.setenv("QUILL_SAFE_MODE", "1")
    host = _cast_host(PodcastPlayerState.PAUSED, monkeypatch)
    assert _close_cast(host)
    assert calls == []


def test_cast_close_still_closes_when_the_sync_raises(monkeypatch, tmp_path, caplog):
    monkeypatch.setattr(command, "load_config", lambda _h: _config(tmp_path))
    monkeypatch.setattr(command, "load_phrase", lambda: "")
    monkeypatch.setattr(command, "app_data_dir", lambda: tmp_path)

    def boom(**_kwargs):
        raise PermissionError("private test path")

    monkeypatch.setattr(interchange, "sync_interchange", boom)
    host = _cast_host(PodcastPlayerState.PAUSED, monkeypatch)
    assert _close_cast(host)
    host.frame.Close.assert_called_once()
    host._announce.assert_called_once()  # only "Closing Cast"; the failure is not spoken
    assert "private test path" not in caplog.text


def test_cast_close_gives_up_at_the_deadline_on_a_stuck_folder(monkeypatch, tmp_path):
    release = threading.Event()
    monkeypatch.setattr(command, "load_config", lambda _h: _config(tmp_path))
    monkeypatch.setattr(command, "load_phrase", lambda: "")
    monkeypatch.setattr(command, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(interchange, "sync_interchange", lambda **_k: release.wait(30))
    monkeypatch.setattr(command, "CLOSE_SYNC_WAIT_S", 0.2)
    real_start = command.start_close_sync
    monkeypatch.setattr(command, "start_close_sync", lambda h: real_start(h, wait_s=0.2))
    host = _cast_host(PodcastPlayerState.PAUSED, monkeypatch)
    started = time.monotonic()
    try:
        assert _close_cast(host)
        assert time.monotonic() - started < 3.0
        assert host._close_sync.abandoned.is_set()
        host.frame.Close.assert_called_once()
    finally:
        release.set()


def test_cast_forced_close_never_waits(calls, monkeypatch):
    host = _cast_host(PodcastPlayerState.PAUSED, monkeypatch)
    assert close_tasks.begin(host, forced=True) is True
    assert calls == []


# -- QUILL's own close path: PodcastsMixin._shutdown_podcasts ------------------------ #


def _quill_host(state):
    controller = Mock()
    controller.state = SimpleNamespace(state=state)
    host = SimpleNamespace(
        _podcast_runtime_initialized=True,
        _podcast_controller=controller,
        _podcast_check_monitor=None,
        _safe_mode=False,
        _shutdown_podcast_transfers=Mock(),
    )
    return host


def test_quill_close_while_paused_syncs_after_the_player_checkpoints(calls):
    host = _quill_host(PodcastPlayerState.PAUSED)
    order: list[str] = []
    host._podcast_controller.shutdown.side_effect = lambda: order.append("player")
    host._podcast_controller.state = SimpleNamespace(state=PodcastPlayerState.PAUSED)
    PodcastsMixin._shutdown_podcasts(host)
    assert calls == ["sync"]
    assert order == ["player"]


def test_quill_close_stopped_or_safe_mode_or_off_does_not_sync(calls, monkeypatch, tmp_path):
    PodcastsMixin._shutdown_podcasts(_quill_host(PodcastPlayerState.STOPPED))
    safe = _quill_host(PodcastPlayerState.PAUSED)
    safe._safe_mode = True
    PodcastsMixin._shutdown_podcasts(safe)
    monkeypatch.setattr(command, "load_config", lambda _h: _config(tmp_path, sync_on_stop=False))
    PodcastsMixin._shutdown_podcasts(_quill_host(PodcastPlayerState.PLAYING))
    assert calls == []


def test_quill_close_is_bounded_and_survives_a_raising_sync(monkeypatch, tmp_path):
    release = threading.Event()
    monkeypatch.setattr(command, "load_config", lambda _h: _config(tmp_path))
    monkeypatch.setattr(command, "load_phrase", lambda: "")
    monkeypatch.setattr(command, "app_data_dir", lambda: tmp_path)
    monkeypatch.setattr(interchange, "sync_interchange", lambda **_k: release.wait(30))
    started = time.monotonic()
    try:
        done = command.sync_at_close_blocking(
            _quill_host(PodcastPlayerState.PAUSED), was_playing=True, wait_s=0.2
        )
        assert done is False and time.monotonic() - started < 2.0
    finally:
        release.set()

    def boom(**_k):
        raise OSError("private")

    monkeypatch.setattr(interchange, "sync_interchange", boom)
    PodcastsMixin._shutdown_podcasts(_quill_host(PodcastPlayerState.PAUSED))
