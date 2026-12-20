"""The shared update bridge refuses to restart under unfinished work (#2560).

Every app's "Install and restart now" goes through
``quill.ui.update_apply.apply_update_and_restart``, so this is the one check.
"""

from __future__ import annotations

from pathlib import Path

import pytest

import quill.core.self_update as self_update
from quill.core import work_in_progress as wip
from quill.ui.update_apply import apply_update_and_restart


@pytest.fixture(autouse=True)
def _clean():
    wip.reset_for_tests()
    yield
    wip.reset_for_tests()


def _apply(monkeypatch, tmp_path: Path, **kw):
    staged: list[dict] = []
    said: list[str] = []
    errors: list[str] = []
    monkeypatch.setattr(self_update, "begin_self_update", lambda **k: staged.append(k))
    close = apply_update_and_restart(
        target=tmp_path / "Setup.exe",
        portable=False,
        version="1.2.0",
        app_data_dir=tmp_path,
        announce=said.append,
        show_error=errors.append,
        **kw,
    )
    return close, staged, said, errors


def test_a_running_task_turns_now_into_later_and_says_why(monkeypatch, tmp_path) -> None:
    wip.hold(lambda: "Do a Document Task is still running a task")
    close, staged, said, errors = _apply(monkeypatch, tmp_path)
    assert close is False  # the window stays open: nothing is lost
    assert [k["when"] for k in staged] == ["on_close"]
    assert said == [
        "Do a Document Task is still running a task, so update 1.2.0 will be installed "
        "when you close the app, not now."
    ]
    assert errors == []


def test_nothing_unfinished_restarts_now(monkeypatch, tmp_path) -> None:
    close, staged, said, _errors = _apply(monkeypatch, tmp_path)
    assert close is True and [k["when"] for k in staged] == ["now"]
    assert said == ["Installing update 1.2.0 and restarting"]


def test_on_close_is_already_later_and_is_not_questioned(monkeypatch, tmp_path) -> None:
    close, staged, said, _errors = _apply(
        monkeypatch, tmp_path, when="on_close", busy=lambda: "A command is still running"
    )
    assert close is True and [k["when"] for k in staged] == ["on_close"]
    assert said == ["Update 1.2.0 will be installed when you close the app."]
