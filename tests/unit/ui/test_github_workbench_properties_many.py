"""Properties of several rows at once: bounded loading and Retry Failed (#4694 rows 65, 66).

The mixin over fakes, background work inline: no window is built.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.github import batch
from quill.core.github.batch import BatchItem, BatchResult
from quill.core.github.permissions import WriteTier
from quill.core.github.sheet_catalog import Target
from quill.core.workbench.properties import FieldChange
from quill.ui import github_workbench_properties_many as many
from quill.ui.github_workbench_properties_many import GitHubWorkbenchPropertiesManyMixin


class _View:
    """A PropertiesSheet's surface: alive until closed, then its dialog is falsy."""

    def __init__(self) -> None:
        self.dialog: Any = object()
        self.closed_with = 0
        self.saved_calls: list[tuple[str, bool]] = []

    def saved(self, values: Any, said: str, *, close: bool) -> None:
        self.saved_calls.append((said, close))
        if close:
            self.closed_with = 5100
            self.dialog = None


class _Host(GitHubWorkbenchPropertiesManyMixin):
    batch_pace = 0.0

    def __init__(self) -> None:
        self.frame = SimpleNamespace()
        self.said: list[str] = []
        self.results: list[tuple[str, Any]] = []

    def _say(self, text: str) -> None:
        self.said.append(text)

    def _background(self, _name: str, work: Any, done: Any) -> None:
        done(work())

    def github_api(self) -> Any:
        return object()

    def tier_of(self, _target: Any, _changes: Any) -> WriteTier:
        return WriteTier.VISIBLE

    def _save_refused(self, _what: str, _tier: Any) -> bool:
        return False

    def confirm_tier(self, _tier: Any, _words: str, _name: str) -> bool:
        return True

    def record_change(self, *_args: Any) -> None:
        pass

    def show_results(self, title: str, text: str, retry: Any = None) -> None:
        self.results.append((text, retry))


ITEMS = [BatchItem(f"Issue #{n}", {"repo": "o/r", "number": str(n)}, {}) for n in (1, 2)]
CHANGES = [FieldChange("title", "Title", "Old", "New")]


def _results(monkeypatch, *outcomes: list[BatchResult]) -> list[list[str]]:
    sent: list[list[str]] = []
    queue = list(outcomes)

    def run(_api, _sheet, items, _changes, **_kw) -> list[BatchResult]:
        sent.append([item.name for item in items])
        return queue.pop(0)

    monkeypatch.setattr(batch, "run", run)
    return sent


def test_a_partial_failure_keeps_the_sheet_open_with_the_input(monkeypatch) -> None:
    sent = _results(
        monkeypatch,
        [BatchResult("Issue #1", "Done"), BatchResult("Issue #2", "Failed", "refused")],
        [BatchResult("Issue #2", "Done")],
    )
    host, view = _Host(), _View()
    host._apply_many("issue", "issues", ITEMS, CHANGES, {}, view, True)
    assert view.saved_calls[0][1] is False  # OK asked to close, but one failed: stays
    _text, retry = host.results[0]
    assert retry is not None
    retry()
    assert sent == [["Issue #1", "Issue #2"], ["Issue #2"]]
    assert len(view.saved_calls) == 2 and view.dialog is not None


def test_full_success_closes_the_sheet_when_ok_asked(monkeypatch) -> None:
    _results(monkeypatch, [BatchResult("Issue #1", "Done"), BatchResult("Issue #2", "Done")])
    host, view = _Host(), _View()
    host._apply_many("issue", "issues", ITEMS, CHANGES, {}, view, True)
    assert view.saved_calls == [(view.saved_calls[0][0], True)]
    assert host.results[0][1] is None


def test_retry_failed_never_calls_a_closed_sheet(monkeypatch) -> None:
    _results(
        monkeypatch,
        [BatchResult("Issue #1", "Done"), BatchResult("Issue #2", "Failed", "refused")],
        [BatchResult("Issue #2", "Done")],
    )
    host, view = _Host(), _View()
    host._apply_many("issue", "issues", ITEMS, CHANGES, {}, view, False)
    view.dialog = None  # the person closed the sheet before pressing Retry Failed
    view.saved_calls.clear()
    host.results[0][1]()
    assert view.saved_calls == []
    assert len(host.results) == 2  # the retry's results are still shown


# -- row 66: loading many --------------------------------------------------------------


def _targets(count: int) -> list[Target]:
    return [Target("issue", {"repo": "o/r", "number": str(n)}) for n in range(1, count + 1)]


def test_more_than_the_cap_is_refused_before_any_read(monkeypatch) -> None:
    reads: list[Any] = []
    monkeypatch.setattr(many, "load", lambda *a: reads.append(a))
    host = _Host()
    host._open_many(_targets(many.MAX_MANY + 1))
    assert reads == []
    assert host.said == [
        f"Properties opens at most {many.MAX_MANY} issues together; "
        f"{many.MAX_MANY + 1} are selected. Select fewer and try again."
    ]


def test_a_large_load_shows_progress_and_cancel_stops_it(monkeypatch) -> None:
    reads: list[str] = []
    monkeypatch.setattr(
        many, "load", lambda _api, _sheet, ident: reads.append(ident["number"]) or object()
    )
    monkeypatch.setattr(many, "READ_PACE", 0.0)
    shown: list[Any] = []

    class Window:
        def __init__(self, cancel: Any) -> None:
            self.cancel, self.progress, self.finished = cancel, [], False

        def counted(self, done: int, total: int, noun: str) -> None:
            self.progress.append((done, total, noun))
            if done == 3:
                self.cancel()

        def finish(self) -> None:
            self.finished = True

    host = _Host()
    host._many_window = lambda _title, cancel: shown.append(Window(cancel)) or shown[-1]  # type: ignore[method-assign]
    host._show_many = lambda *a: pytest.fail("a cancelled load opens no sheet")  # type: ignore[method-assign]
    host._open_many(_targets(many.PROGRESS_FROM + 2))
    assert reads == ["1", "2", "3", "4"]
    window = shown[0]
    assert window.progress[0] == (0, many.PROGRESS_FROM + 2, "issues") and window.finished
    assert host.said == [
        f"Stopped after reading 4 of {many.PROGRESS_FROM + 2} issues; no sheet was opened."
    ]


def test_a_small_load_opens_without_a_progress_window(monkeypatch) -> None:
    monkeypatch.setattr(many, "load", lambda *_a: "loaded")
    monkeypatch.setattr(many, "load_options", lambda *_a: {"labels": {}})
    opened: list[Any] = []
    host = _Host()
    host._many_window = lambda *_a: pytest.fail("no window for a few")  # type: ignore[method-assign]
    host._show_many = lambda targets, loads, choices, page, field: opened.append(  # type: ignore[method-assign]
        (len(targets), loads, choices)
    )
    host._open_many(_targets(2))
    assert opened == [(2, ["loaded", "loaded"], {"labels": {}})]
