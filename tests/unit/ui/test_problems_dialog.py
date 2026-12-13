"""11.5 wiring: Retry is registered by kind, so a row outlives its session.

A stored callback could not survive a restart; the log does. So the window
looks its handler up by the row's ``kind`` at the moment Retry is pressed,
and a row nothing claims says so rather than pretending.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from quill.core import problem_log
from quill.ui import problems_dialog


@pytest.fixture(autouse=True)
def _no_handlers() -> object:
    problems_dialog.clear_retries()
    yield
    problems_dialog.clear_retries()


def _problem(kind: str = problem_log.KIND_FEED) -> problem_log.Problem:
    return problem_log.Problem(kind=kind, subject="The Daily", reason="404", target="show-1")


def test_a_row_no_handler_claims_cannot_be_retried() -> None:
    assert problems_dialog.can_retry(_problem()) is False
    assert problems_dialog.can_retry(None) is False


def test_a_registered_handler_claims_its_kind_and_says_the_outcome() -> None:
    seen: list[str] = []

    def _handler(problem: problem_log.Problem) -> str:
        seen.append(problem.target)
        return f"Refreshing {problem.subject}..."

    problems_dialog.register_retry(problem_log.KIND_FEED, _handler)
    assert problems_dialog.can_retry(_problem()) is True
    assert problems_dialog.retry(_problem()) == "Refreshing The Daily..."
    assert seen == ["show-1"]


def test_registering_twice_replaces_rather_than_stacks() -> None:
    problems_dialog.register_retry(problem_log.KIND_FEED, lambda _p: "first")
    problems_dialog.register_retry(problem_log.KIND_FEED, lambda _p: "second")
    assert problems_dialog.retry(_problem()) == "second"


def test_a_handler_that_raises_says_so_rather_than_taking_the_window_down() -> None:
    def _boom(_problem: problem_log.Problem) -> str:
        raise OSError("the feed host is unreachable")

    problems_dialog.register_retry(problem_log.KIND_FEED, _boom)
    assert problems_dialog.retry(_problem()) == (
        "Could not retry The Daily: the feed host is unreachable."
    )


def test_an_unclaimed_kind_refuses_in_words() -> None:
    assert problems_dialog.retry(_problem(problem_log.KIND_STREAM)) == (
        "Nothing here can retry a stream problem."
    )


def test_a_silent_handler_still_produces_a_sentence() -> None:
    problems_dialog.register_retry(problem_log.KIND_FEED, lambda _p: "")
    assert problems_dialog.retry(_problem()) == "Retrying The Daily."


def test_both_apps_register_the_kinds_they_record() -> None:
    """The kinds each app writes must be the kinds it can retry, or a row is
    recorded that its own app cannot act on."""
    from pathlib import Path

    radio = (
        Path(__file__).resolve().parents[3] / "quill" / "ui" / "radio" / "problem_retries.py"
    ).read_text(encoding="utf-8")
    cast = (
        Path(__file__).resolve().parents[3] / "quill" / "ui" / "podcasts" / "problem_retries.py"
    ).read_text(encoding="utf-8")
    assert "KIND_STREAM" in radio and "KIND_DOWNLOAD" in radio
    assert "KIND_FEED" in cast and "KIND_DOWNLOAD" in cast


# --- The window itself (issue-3820-016 and issue-3820-017) -----------------


def test_retry_help_says_what_it_does_for_a_retryable_row_and_why_not_otherwise() -> None:
    problems_dialog.register_retry(problem_log.KIND_FEED, lambda _p: "ok")
    assert problems_dialog.retry_help_text(_problem()) == problems_dialog.RETRY_HELP
    assert problems_dialog.retry_help_text(None) == problems_dialog.RETRY_HELP
    assert problems_dialog.retry_help_text(_problem(problem_log.KIND_STREAM)) == (
        "This app cannot retry a stream problem from here."
    )


def test_the_clear_question_counts_rows_and_warns_it_cannot_be_undone() -> None:
    assert problems_dialog.clear_question(1).startswith("Clear all 1 problem row?")
    assert "cannot be undone" in problems_dialog.clear_question(3)
    assert problems_dialog.clear_question(3).startswith("Clear all 3 problem rows?")


class _Host:
    """Drives the real window: *script* runs inside its modal loop."""

    def __init__(self, frame: Any, script: Callable[[Any], None], answers: list[int]) -> None:
        self.frame = frame
        self.script = script
        self.answers = answers
        self.announced: list[str] = []
        self.questions: list[str] = []

    def _announce(self, text: str) -> None:
        self.announced.append(text)

    def _show_modal_dialog(self, dialog: Any, title: str) -> int:
        import wx

        if isinstance(dialog, wx.MessageDialog):
            self.questions.append(title)
            return self.answers.pop(0)
        self.script(dialog)
        return int(wx.ID_CLOSE)


def _buttons(dialog: Any) -> dict[str, Any]:
    import wx

    return {
        child.GetLabel().replace("&", ""): child
        for child in dialog.GetChildren()
        if isinstance(child, wx.Button)
    }


def _listbox(dialog: Any) -> Any:
    import wx

    return next(c for c in dialog.GetChildren() if isinstance(c, wx.ListBox))


def _press(button: Any) -> None:
    import wx

    event = wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId())
    event.SetEventObject(button)
    button.GetEventHandler().ProcessEvent(event)


def _select(listbox: Any, index: int) -> None:
    import wx

    listbox.SetSelection(index)
    event = wx.CommandEvent(wx.EVT_LISTBOX.typeId, listbox.GetId())
    event.SetEventObject(listbox)
    event.SetInt(index)
    listbox.GetEventHandler().ProcessEvent(event)


@pytest.fixture
def window(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wx_session_app: Any) -> Any:
    import wx

    from quill.ui.app_context_help import ensure_help_provider
    from tests.wx_session import patch_call_after

    # SetHelpText stores nothing without a provider, as at app activation.
    ensure_help_provider(wx)
    patch_call_after(monkeypatch, lambda *_a, **_k: None)
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    # Newest first: the stream row (nothing retries it) above the feed row.
    problem_log.save_problems(
        tmp_path, [_problem(problem_log.KIND_STREAM), _problem(problem_log.KIND_FEED)]
    )
    frame = wx.Frame(None)
    yield frame, tmp_path
    frame.Destroy()


def test_retry_help_comes_back_when_a_retryable_row_is_selected(window: Any) -> None:
    frame, _data = window
    problems_dialog.register_retry(problem_log.KIND_FEED, lambda _p: "ok")
    seen: dict[str, Any] = {}

    def script(dialog: Any) -> None:
        retry_btn = _buttons(dialog)["Retry"]
        seen["first"] = (retry_btn.IsEnabled(), retry_btn.GetHelpText())
        _select(_listbox(dialog), 1)
        seen["second"] = (retry_btn.IsEnabled(), retry_btn.GetHelpText())

    host = _Host(frame, script, [])
    problems_dialog.show_recent_problems(host)
    assert seen["first"] == (False, "This app cannot retry a stream problem from here.")
    assert seen["second"] == (True, problems_dialog.RETRY_HELP)
    assert host.announced == []


def test_clear_list_asks_first_and_no_keeps_the_saved_log(window: Any) -> None:
    import wx

    frame, data = window
    seen: dict[str, Any] = {}

    def script(dialog: Any) -> None:
        _press(_buttons(dialog)["Clear List"])
        seen["rows"] = _listbox(dialog).GetCount()

    host = _Host(frame, script, [wx.ID_NO])
    problems_dialog.show_recent_problems(host)
    assert host.questions == [problems_dialog.CLEAR_TITLE]
    assert len(problem_log.load_problems(data)) == 2
    assert seen["rows"] == 2
    # Declining is silent: focus returns to Clear List and the reader says so.
    assert host.announced == []


def test_clear_list_deletes_only_after_yes_and_says_so_once(window: Any) -> None:
    import wx

    frame, data = window
    seen: dict[str, Any] = {}

    def script(dialog: Any) -> None:
        clear_btn = _buttons(dialog)["Clear List"]
        _press(clear_btn)
        seen["after"] = (_listbox(dialog).GetCount(), clear_btn.IsEnabled())

    host = _Host(frame, script, [wx.ID_YES])
    problems_dialog.show_recent_problems(host)
    assert host.questions == [problems_dialog.CLEAR_TITLE]
    assert problem_log.load_problems(data) == []
    assert seen["after"] == (0, False)
    assert host.announced == ["Cleared 2 problem row(s)."]
