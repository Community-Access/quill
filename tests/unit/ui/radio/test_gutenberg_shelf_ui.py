"""Refresh Audiobook List and the one launch question (Quill Radio 4.0.0).

The work is in :mod:`quill.core.radio.gutenberg_shelf` and tested there; these
hold the app half to its rules: the question is asked once and Not now is
remembered, Download and the command both fetch, success says the count,
failure keeps the list and says why, Safe Mode fetches nothing, and the
download never runs on the UI thread.
"""

from __future__ import annotations

import threading
from types import SimpleNamespace

import pytest

from quill.core.radio import gutenberg_shelf
from quill.core.radio.gutenberg_shelf import RefreshOutcome
from quill.ui.radio import gutenberg_shelf_ui as ui


class _Manager:
    """Runs each task on a worker thread, then its callback on this one --
    the task manager's real contract, observable."""

    def __init__(self) -> None:
        self.names: list[str] = []
        self.worker_threads: list[threading.Thread] = []

    def submit(self, name, func, *, on_success=None, on_failure=None, **_kw):
        self.names.append(name)
        box: dict = {}

        def run() -> None:
            self.worker_threads.append(threading.current_thread())
            token = SimpleNamespace(is_cancelled=lambda: False)
            try:
                box["ok"] = func(cancellation_token=token, operation_id="t")
            except BaseException as error:  # noqa: BLE001
                box["error"] = error

        worker = threading.Thread(target=run)
        worker.start()
        worker.join()
        if "error" in box:
            on_failure and on_failure("t", box["error"])
        else:
            on_success and on_success("t", box["ok"])
        return SimpleNamespace(future=None)


def _host(*, safe_mode: bool = False) -> SimpleNamespace:
    said: list[str] = []
    return SimpleNamespace(
        _safe_mode=safe_mode,
        _task_manager=_Manager(),
        _announce=said.append,
        said=said,
        _radio_history=SimpleNamespace(browse_sources_enabled=None),
        frame=SimpleNamespace(IsShown=lambda: True),
    )


@pytest.fixture(autouse=True)
def _isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path / "profile"))
    ui._STATE["running"] = False
    monkeypatch.setattr(ui, "_modal_open", lambda _wx: False)
    yield
    ui._STATE["running"] = False


def _fake_refresh(monkeypatch, outcome, calls):
    def refresh(*, safe_mode=False, cancelled=lambda: False, **_kw):
        calls.append(threading.current_thread())
        assert safe_mode is False and cancelled() is False
        return outcome

    monkeypatch.setattr(gutenberg_shelf, "refresh", refresh)


def test_the_command_downloads_off_the_ui_thread_and_says_the_count(monkeypatch) -> None:
    calls: list = []
    _fake_refresh(monkeypatch, RefreshOutcome(True, 1111, 0), calls)
    host = _host()
    assert ui.refresh_command(host)
    assert host._task_manager.names == ["radio-audiobook-list"]
    assert calls and calls[0] is not threading.main_thread()
    assert host.said == [
        "Downloading the audiobook list.",
        "Audiobook list downloaded: 1,111 books.",
    ]


def test_a_failed_or_short_download_keeps_the_list_and_says_why(monkeypatch) -> None:
    calls: list = []
    _fake_refresh(
        monkeypatch,
        RefreshOutcome(False, 1111, 1111, "Project Gutenberg answered with error 503."),
        calls,
    )
    host = _host()
    ui.refresh_command(host, announce_start=False)
    assert host.said == [
        "The audiobook list could not be updated. Project Gutenberg answered with "
        "error 503. Your list of 1,111 books is unchanged."
    ]
    host.said.clear()
    _fake_refresh(
        monkeypatch,
        RefreshOutcome(False, 0, 0, "Project Gutenberg's list had no audiobooks."),
        calls,
    )
    ui.refresh_command(host, announce_start=False)
    assert host.said == [
        "The audiobook list could not be downloaded. Project Gutenberg's list had no audiobooks."
    ]


def test_an_unexpected_error_still_says_one_line(monkeypatch) -> None:
    def boom(**_kw):
        raise RuntimeError("disk full")

    monkeypatch.setattr(gutenberg_shelf, "refresh", boom)
    host = _host()
    ui.refresh_command(host, announce_start=False)
    assert host.said == [
        "The audiobook list could not be downloaded. Try Refresh Audiobook List again later."
    ]
    assert ui._STATE["running"] is False


def test_safe_mode_fetches_nothing(monkeypatch) -> None:
    calls: list = []
    _fake_refresh(monkeypatch, RefreshOutcome(True, 1, 0), calls)
    host = _host(safe_mode=True)
    assert not ui.refresh_command(host)
    assert calls == [] and host._task_manager.names == []
    assert "Safe Mode" in host.said[0]
    assert not ui.should_ask(host)


def test_one_download_at_a_time(monkeypatch) -> None:
    host = _host()
    ui._STATE["running"] = True
    assert not ui.refresh_command(host)
    assert host.said == [
        "The audiobook list is already downloading. You will hear when it finishes."
    ]


def test_first_launch_asks_once_and_not_now_is_remembered(monkeypatch) -> None:
    asked: list = []
    monkeypatch.setattr(ui, "ask", lambda host: asked.append(1) or False)
    host = _host()
    assert ui.maybe_ask_at_launch(host)
    assert asked == [1] and gutenberg_shelf.prompt_declined()
    assert not ui.maybe_ask_at_launch(host)  # the next launch does not ask again
    assert asked == [1] and host._task_manager.names == []


def test_download_at_the_question_fetches_and_then_it_is_not_asked(monkeypatch) -> None:
    monkeypatch.setattr(ui, "ask", lambda host: True)

    def refresh(**_kw):
        gutenberg_shelf.save([gutenberg_shelf.ShelfBook("1", "Emma")])
        return RefreshOutcome(True, 1, 0)

    monkeypatch.setattr(gutenberg_shelf, "refresh", refresh)
    host = _host()
    assert ui.maybe_ask_at_launch(host)
    assert host._task_manager.names == ["radio-audiobook-list"]
    assert host.said == ["Audiobook list downloaded: 1 book."]
    assert not ui.should_ask(host)


def test_no_question_when_the_branch_is_hidden_or_a_list_exists(monkeypatch) -> None:
    host = _host()
    host._radio_history.browse_sources_enabled = ("favorites",)
    assert not ui.should_ask(host)
    host._radio_history.browse_sources_enabled = None
    gutenberg_shelf.save([gutenberg_shelf.ShelfBook("1", "Emma")])
    assert not ui.should_ask(host)


def test_the_question_waits_for_another_modal(monkeypatch) -> None:
    later: list = []
    monkeypatch.setattr(ui, "_modal_open", lambda _wx: True)
    monkeypatch.setattr(ui, "ask", lambda host: pytest.fail("asked over a modal"))
    import wx

    monkeypatch.setattr(wx, "CallLater", lambda ms, fn, *a, **k: later.append((ms, k)))
    assert not ui.maybe_ask_at_launch(_host())
    assert later == [(ui._RETRY_MS, {"attempt": 1})]


def test_the_tree_row_downloads_then_reloads_the_branch(monkeypatch) -> None:
    from quill.ui.radio import browse_actions, browse_refresh

    _fake_refresh(monkeypatch, RefreshOutcome(True, 5, 0), [])
    reloaded: list = []
    monkeypatch.setattr(
        browse_refresh, "reload_source_branch", lambda host, node_id: reloaded.append(node_id)
    )
    app = _host()
    tree_host = SimpleNamespace(_download_host=app, _tree=object(), _announce=app._announce)
    browse_actions.perform(tree_host, "gutenbergdownload")
    assert app._task_manager.names == ["radio-audiobook-list"]
    assert reloaded == ["gutenberg"]
    assert app.said[-1] == "Audiobook list downloaded: 5 books."


def test_the_dialog_is_asked_through_the_modal_path(wx_session_app) -> None:
    import wx

    shown: list = []

    def show(dialog, label):
        shown.append((label, dialog.GetTitle(), [c.GetLabel() for c in dialog.GetChildren()]))
        return wx.ID_CANCEL

    host = SimpleNamespace(frame=None, _show_modal_dialog=show)
    assert ui.ask(host) is False
    label, title, children = shown[0]
    assert label == title == ui.PROMPT_TITLE
    children = [" ".join(text.split()) for text in children]
    assert ui.PROMPT_TEXT in children and "Download" in children and "Not now" in children
