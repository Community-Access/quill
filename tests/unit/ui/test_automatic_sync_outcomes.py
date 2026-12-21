"""Automatic Listening Places announcements through synthetic task results."""

from types import SimpleNamespace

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


def _host(monkeypatch, tmp_path):
    heard = []
    host = SimpleNamespace(_task_manager=FakeTaskManager(), _announce=heard.append)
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
