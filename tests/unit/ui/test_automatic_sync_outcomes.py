"""Automatic Listening Places announcements through synthetic task results."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from quill.core.sync import places_config
from quill.core.sync import places_interchange as interchange
from quill.ui import sync_places_command as command


class FakeTaskManager:
    def __init__(self):
        self.submitted = []

    def submit(self, name, work, **callbacks):
        self.submitted.append((name, work, callbacks))

    def finish(self):
        name, work, callbacks = self.submitted.pop(0)
        try:
            result = work()
        except Exception as error:
            callbacks["on_failure"](name, error)
        else:
            callbacks["on_success"](name, result)
        return name


class _Frame(SimpleNamespace):
    """A Cast host: real attributes as set, any other lookup is a harmless stub.

    The Listening Places bookkeeping names are the exception, so the code under
    test sees them absent exactly as on a real host before the first stop.
    """

    def __getattr__(self, name):
        if name.startswith(("_places", "_automatic", "_last_automatic", "__")):
            raise AttributeError(name)
        return MagicMock()


def _host(monkeypatch, tmp_path):
    heard = []
    host = _Frame(_task_manager=FakeTaskManager(), _announce=heard.append)
    config = places_config.PlacesConfig(
        enabled=True,
        sync_on_stop=True,
        remote_dir=str(tmp_path),
        interchange=True,
        encrypted=False,
        device_id="fake",
    )
    monkeypatch.setattr(command, "load_config", lambda _host: config)
    monkeypatch.setattr(command, "load_phrase", lambda: "")
    monkeypatch.setattr(command, "app_data_dir", lambda: tmp_path)
    return host, heard


def test_automatic_sync_task_failure_is_reported_once_until_recovery(monkeypatch, tmp_path, caplog):
    host, heard = _host(monkeypatch, tmp_path)
    results = iter([
        PermissionError("private test path"),
        PermissionError("private test path"),
        interchange.InterchangeReport(),
        PermissionError("private test path"),
    ])

    def fake_sync(**_kwargs):
        result = next(results)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(interchange, "sync_interchange", fake_sync)

    assert command.sync_at_launch(host)
    assert heard == []
    assert host._task_manager.finish() == "sync-places-launch"
    assert len(heard) == 1 and "try Sync Now" in heard[0]
    assert "private test path" not in heard[0]
    assert command.sync_in_background(host)
    host._task_manager.finish()
    assert len(heard) == 1
    assert command.sync_in_background(host)
    host._task_manager.finish()
    assert len(heard) == 1
    assert command.sync_in_background(host)
    host._task_manager.finish()
    assert len(heard) == 2
    assert "sync-places-launch needs attention after an automatic sync" in caplog.text
    assert "private test path" not in caplog.text


def test_automatic_sync_does_not_repeat_returned_problem(monkeypatch, tmp_path):
    host, heard = _host(monkeypatch, tmp_path)
    monkeypatch.setattr(
        interchange,
        "sync_interchange",
        lambda **_kwargs: interchange.InterchangeReport(problems=["The shared folder is offline."]),
    )

    for entry in (command.sync_at_launch, command.sync_in_background):
        assert entry(host)
        host._task_manager.finish()

    assert heard == ["The shared folder is offline."]


# -- "sync when playback stops" (#4705 row 29) -------------------------------


def _state(name):
    from quill.ui.podcasts.player_controller import PodcastPlaybackState, PodcastPlayerState

    return PodcastPlaybackState(getattr(PodcastPlayerState, name), None, None, "")


def _drive(frame, name):
    """Run the real PodcastsMixin handler against the host, everything else stubbed."""
    from quill.ui.main_frame_podcasts import PodcastsMixin

    frame._cast_closing = False
    frame._cast_closed = False
    PodcastsMixin._on_podcast_state_changed(frame, _state(name))


def _ok(monkeypatch):
    monkeypatch.setattr(
        interchange, "sync_interchange", lambda **_kwargs: interchange.InterchangeReport()
    )


def test_playback_stop_runs_background_sync_through_the_real_handler(
    wx_session_app, monkeypatch, tmp_path
):
    host, _heard = _host(monkeypatch, tmp_path)
    _ok(monkeypatch)
    _drive(host, "PLAYING")
    assert host._task_manager.submitted == []
    _drive(host, "STOPPED")
    assert [entry[0] for entry in host._task_manager.submitted] == ["sync-places"]


def test_playback_stop_does_nothing_when_setting_is_off(wx_session_app, monkeypatch, tmp_path):
    host, _heard = _host(monkeypatch, tmp_path)
    config = places_config.PlacesConfig(
        enabled=True,
        sync_on_stop=False,
        remote_dir=str(tmp_path),
        interchange=True,
        encrypted=False,
        device_id="fake",
    )
    monkeypatch.setattr(command, "load_config", lambda _host: config)
    _drive(host, "PLAYING")
    _drive(host, "STOPPED")
    assert host._task_manager.submitted == []


def test_playback_stop_is_debounced_and_never_overlaps(wx_session_app, monkeypatch, tmp_path):
    host, _heard = _host(monkeypatch, tmp_path)
    _ok(monkeypatch)
    now = [1000.0]
    monkeypatch.setattr(command.time, "monotonic", lambda: now[0])
    _drive(host, "PLAYING")
    _drive(host, "STOPPED")
    assert len(host._task_manager.submitted) == 1
    # Still running: a second stop a minute later must not start another.
    now[0] += 120
    _drive(host, "PLAYING")
    _drive(host, "STOPPED")
    assert len(host._task_manager.submitted) == 1
    host._task_manager.finish()
    # The blocked attempt did not count: a stop now, a minute past the last sync, runs.
    _drive(host, "PLAYING")
    _drive(host, "STOPPED")
    assert len(host._task_manager.submitted) == 1
    host._task_manager.finish()
    # Finished, but inside the minute: debounced.
    now[0] += 10
    _drive(host, "PLAYING")
    _drive(host, "STOPPED")
    assert host._task_manager.submitted == []
    now[0] += 61
    _drive(host, "PLAYING")
    _drive(host, "STOPPED")
    assert len(host._task_manager.submitted) == 1


def test_repeated_stopped_and_error_do_not_sync(wx_session_app, monkeypatch, tmp_path):
    host, _heard = _host(monkeypatch, tmp_path)
    _ok(monkeypatch)
    _drive(host, "STOPPED")
    _drive(host, "STOPPED")
    _drive(host, "PLAYING")
    _drive(host, "ERROR")
    _drive(host, "STOPPED")
    assert host._task_manager.submitted == []


def test_playback_stop_failure_is_logged_and_spoken_once(
    wx_session_app, monkeypatch, tmp_path, caplog
):
    host, heard = _host(monkeypatch, tmp_path)
    now = [1000.0]
    monkeypatch.setattr(command.time, "monotonic", lambda: now[0])

    def boom(**_kwargs):
        raise PermissionError("private test path")

    monkeypatch.setattr(interchange, "sync_interchange", boom)
    for _ in range(2):
        _drive(host, "PLAYING")
        _drive(host, "STOPPED")
        host._task_manager.finish()
        now[0] += 120
    assert len(heard) == 1 and "try Sync Now" in heard[0]
    assert "sync-places needs attention after an automatic sync" in caplog.text
    assert "private test path" not in caplog.text
    assert host._automatic_sync_running is False
    _ok(monkeypatch)
    _drive(host, "PLAYING")
    _drive(host, "STOPPED")
    host._task_manager.finish()
    assert host._last_automatic_sync_problem == ""
