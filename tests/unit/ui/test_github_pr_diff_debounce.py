"""Arrowing through the PR diff file list does not start a fetch per file (#3746).

The dialog is built without a window (``__new__``) and given the few controls the
selection handler touches, so nothing is shown and nothing leaves the machine.
"""

from __future__ import annotations

from types import SimpleNamespace

from quill.ui import github_pr_diff_dialog as module
from quill.ui.github_pr_diff_dialog import GitHubPullDiffDialog


class _Text:
    def __init__(self) -> None:
        self.value = ""

    def SetValue(self, value: str) -> None:  # noqa: N802 - wx shape
        self.value = value


class _Button:
    def Enable(self, _on: bool) -> None:  # noqa: N802 - wx shape
        return None


class _Files:
    def __init__(self) -> None:
        self.selection = 0

    def GetSelection(self) -> int:  # noqa: N802 - wx shape
        return self.selection


class _Later:
    """wx.CallLater that fires only when the test says so."""

    def __init__(self, _ms: int, fn) -> None:
        self.fn = fn
        self.stopped = False

    def Stop(self) -> None:  # noqa: N802 - wx shape
        self.stopped = True

    def fire(self) -> None:
        if not self.stopped:
            self.fn()


def _dialog(monkeypatch, file_count: int = 4):
    started: list[object] = []

    class _Thread:
        def __init__(self, target, daemon: bool = False) -> None:
            self.target = target

        def start(self) -> None:
            started.append(self.target)

    monkeypatch.setattr(module, "threading", SimpleNamespace(Thread=_Thread))
    timers: list[_Later] = []

    def call_later(ms: int, fn) -> _Later:
        timer = _Later(ms, fn)
        timers.append(timer)
        return timer

    files = [
        SimpleNamespace(
            filename=f"f{n}.py",
            status="modified",
            previous_filename="",
            patch="",
            additions=1,
            deletions=0,
        )
        for n in range(file_count)
    ]
    dialog = GitHubPullDiffDialog.__new__(GitHubPullDiffDialog)
    dialog._wx = SimpleNamespace(CallLater=call_later, CallAfter=lambda *a: None)
    dialog._provider = SimpleNamespace(fetch_file_text=lambda *a: "")
    dialog._repo = "o/r"
    dialog._diff = SimpleNamespace(
        files=files, base_sha="b", head_sha="h", base_ref="main", head_ref="topic"
    )
    dialog._announce = lambda _m: None
    dialog._initial_file = ""
    dialog._initial_line = 0
    dialog._initial_side = "RIGHT"
    dialog._load_token = 0
    dialog._fetch_timer = None
    dialog._closed = False
    dialog._current_file = None
    dialog._last_diff_text = ""
    dialog._ai_in_flight = False
    dialog._files = _Files()
    dialog._detail = _Text()
    dialog._hunk = _Text()
    dialog._explain_btn = _Button()
    dialog._fill_patch_lines = lambda _file: None
    return dialog, started, timers


def test_a_run_of_arrow_keys_starts_one_fetch_for_the_file_it_stops_on(monkeypatch) -> None:
    dialog, started, timers = _dialog(monkeypatch)
    for index in range(4):
        dialog._files.selection = index
        dialog._on_select(object())
    assert started == [], "nothing is fetched while the person is still arrowing"
    for timer in timers:
        timer.fire()
    assert len(started) == 1
    assert dialog._current_file.filename == "f3.py"
    assert dialog._detail.value == "Comparing f3.py..."


def test_the_first_file_loads_at_once_when_the_dialog_opens(monkeypatch) -> None:
    dialog, started, timers = _dialog(monkeypatch)
    dialog._on_select(None)
    assert len(started) == 1 and timers == []


def test_a_fetch_waiting_out_the_delay_is_dropped_when_the_dialog_closes(monkeypatch) -> None:
    dialog, started, timers = _dialog(monkeypatch)
    dialog._files.selection = 1
    dialog._on_select(object())
    # What show() does after the modal returns.
    dialog._closed = True
    dialog._load_token += 1
    dialog._cancel_pending_fetch()
    for timer in timers:
        timer.fire()
    assert started == []
    assert timers[0].stopped
