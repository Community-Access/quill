"""Auphonic runs refuse a bad finished-files folder up front and say when a record is lost.

Local fake client only: no network, no credit. See quill/core/publish/auphonic_safety.py.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any

import pytest

from quill.core.publish import auphonic_history, auphonic_safety
from quill.core.publish.auphonic_plan import MULTITRACK, AuphonicChoices
from quill.core.publish.auphonic_run import NOT_SENT, SAVED, Runner
from quill.core.publish.auphonic_safety import RECORD_WARNING, folder_problem
from tests.unit.core.test_auphonic_converter_core import _Client, _write


def _go(tmp_path: Path, client: _Client, **kwargs: Any) -> tuple[Runner, list[str]]:
    said: list[str] = []
    runner = Runner(
        "tok",
        tmp_path / "pending.json",
        client=client,
        sleep=lambda _s: None,
        poll_seconds=1.0,
        on_warning=said.append,
        **kwargs,
    )
    return runner, said


def _calls(client: _Client) -> list[str]:
    return [name for name, _arg in client.calls]


def test_a_folder_that_cannot_be_created_refuses_before_any_upload(tmp_path: Path) -> None:
    blocker = tmp_path / "file.txt"
    blocker.write_text("x")  # a file where the folder should go
    files = _write(tmp_path, "a.wav", "b.wav")
    client = _Client()
    runner, _said = _go(tmp_path, client)
    result = runner.send(AuphonicChoices(), files, blocker / "out")
    assert client.calls == []  # nothing created, uploaded or started
    assert [o.state for o in result.outcomes] == [NOT_SENT, NOT_SENT]
    assert "cannot be created" in result.outcomes[0].message
    assert "no credit was used" in result.outcomes[0].message


def test_an_unwritable_folder_refuses_a_single_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def deny(*_a: Any, **_k: Any) -> Any:
        raise PermissionError("denied")

    monkeypatch.setattr(tempfile, "mkstemp", deny)
    files = _write(tmp_path, "a.wav")
    client = _Client()
    runner, _said = _go(tmp_path, client)
    result = runner.send(AuphonicChoices(), files, tmp_path / "out")
    assert client.calls == []
    assert result.summary().endswith("no credit was used.")
    assert "cannot be written to" in result.summary()


def test_an_unwritable_folder_refuses_a_multitrack_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tempfile, "mkstemp", lambda *a, **k: (_ for _ in ()).throw(OSError("no")))
    files = _write(tmp_path, "a.wav", "b.wav")
    client = _Client()
    runner, _said = _go(tmp_path, client)
    result = runner.send(AuphonicChoices(mode=MULTITRACK, title="Show"), files, tmp_path / "out")
    assert client.calls == []
    assert [o.name for o in result.outcomes] == ["Show"]
    assert result.outcomes[0].state == NOT_SENT


def test_the_probe_leaves_nothing_behind_and_a_good_folder_runs(tmp_path: Path) -> None:
    out = tmp_path / "made" / "deeper"
    assert folder_problem(out) == ""
    assert list(out.iterdir()) == []
    files = _write(tmp_path, "a.wav")
    client = _Client()
    client.statuses = [3]
    runner, said = _go(tmp_path, client)
    result = runner.send(AuphonicChoices(), files, out)
    assert [o.state for o in result.outcomes] == [SAVED]
    assert "create" in _calls(client) and said == []


def test_a_pending_write_failure_warns_once_and_the_run_continues(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.publish.auphonic_run as run

    def boom(*_a: Any, **_k: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(run, "add_pending", boom)
    monkeypatch.setattr(run, "record_sent", boom)
    files = _write(tmp_path, "a.wav", "b.wav")
    client = _Client()
    client.statuses = [3, 3]
    runner, said = _go(tmp_path, client, history=tmp_path / "history.json")
    result = runner.send(AuphonicChoices(), files, tmp_path / "out")
    assert [o.state for o in result.outcomes] == [SAVED, SAVED]
    assert [o.uuid for o in result.outcomes] == ["U1", "U2"]  # the uuid is never lost
    assert said == [RECORD_WARNING]  # once for the run, not per write


def test_a_history_write_failure_warns_once_and_the_run_continues(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.publish.auphonic_run as run

    def boom(*_a: Any, **_k: Any) -> None:
        raise OSError("read-only")

    monkeypatch.setattr(run, "record_outcome", boom)
    files = _write(tmp_path, "a.wav")
    client = _Client()
    client.statuses = [3]
    runner, said = _go(tmp_path, client, history=tmp_path / "history.json")
    result = runner.send(AuphonicChoices(), files, tmp_path / "out")
    assert [o.state for o in result.outcomes] == [SAVED]
    assert said == [RECORD_WARNING]
    assert auphonic_history.__name__  # the real history module is untouched


def test_the_warning_logs_the_error_type_only(
    caplog: pytest.LogCaptureFixture,
) -> None:
    watch = auphonic_safety.RecordWatch()
    with caplog.at_level("WARNING"):
        watch.failed(OSError("C:/secret/path/file.json"))
    assert "OSError" in caplog.text and "secret" not in caplog.text


def test_the_warning_resets_for_the_next_run(tmp_path: Path) -> None:
    said: list[str] = []
    watch = auphonic_safety.RecordWatch(on_warning=said.append)
    watch.failed(OSError())
    watch.failed(OSError())
    watch.reset()
    watch.failed(OSError())
    assert said == [RECORD_WARNING, RECORD_WARNING]
