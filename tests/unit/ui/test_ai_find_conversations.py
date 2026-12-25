"""Find in Saved Conversations (#2535): the window, in the shared conversation window.

The search itself is tested wx-free in
``tests/unit/core/ai/test_session_search.py``. Here: the search runs off the UI
thread and can be stopped, progress and the result are spoken, Enter opens the
conversation on the matching message and branch, and the last search is kept.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.ai import sessions as store  # noqa: E402
from quill.core.ai.gateway_client import GatewayLimits  # noqa: E402
from quill.core.ai.session_search import KEEP_SECONDS, ResultCache  # noqa: E402


@pytest.fixture(scope="module")
def wx_app():
    from quill.ui.app_context_help import ensure_help_provider

    app = shared_wx_app()
    ensure_help_provider()
    yield app


def _saved(directory: Path, *exchanges: tuple[str, str]) -> store.WritingSession:
    session = None
    for question, answer in exchanges:
        session = store.record_exchange(session, question, answer, directory=directory)
    assert session is not None
    return session


class _Later:
    """Stands in for the background worker: runs the search when told to."""

    def __init__(self) -> None:
        self.jobs: list[tuple[Any, Any]] = []

    def __call__(self, work: Any, done: Any) -> None:
        self.jobs.append((work, done))

    def finish(self) -> None:
        work, done = self.jobs.pop(0)
        done(work())


def _now(work: Any, done: Any) -> None:
    done(work())


def _dialog(directory: Path, said: list[str], **kwargs: Any) -> Any:
    from quill.ui.hosted_ai_find_chats import FindConversationsDialog

    kwargs.setdefault("run", _now)
    return FindConversationsDialog(
        None, directory, said.append, kwargs.pop("cache", ResultCache()), **kwargs
    )


def test_a_search_lists_sentences_and_says_the_count_once(wx_app, tmp_path) -> None:
    _saved(tmp_path, ("How do I build?", "The database migration ran first."))
    _saved(tmp_path, ("Regex?", "Use a look behind."))
    said: list[str] = []
    dialog = _dialog(tmp_path, said)
    try:
        assert dialog.results.GetString(0) == "No results yet."
        dialog.query.SetValue("migration")
        dialog.find()
        assert said == ["Searching 2 conversations.", "1 match in 2 conversations."]
        row = dialog.results.GetString(0)
        assert row.startswith("How do I build?, today ") and "database migration ran" in row
        assert not dialog.searching and dialog._find.GetLabel() == "&Find"
        # A finished search with nothing found says so in the list too.
        dialog.query.SetValue("zebra")
        dialog.find()
        assert said[-1] == "No matches in 2 conversations."
        assert dialog.results.GetString(0) == "No matches."
        dialog.open_current()
        assert said[-1] == "There is no result to open." and dialog.chosen is None
    finally:
        dialog.Destroy()


def test_focus_is_not_pulled_away_from_someone_typing_new_words(wx_app, tmp_path) -> None:
    _saved(tmp_path, ("needle", "needle answer"))
    runs = _Later()
    dialog = _dialog(tmp_path, [], run=runs)
    moved: list[bool] = []
    dialog.results.SetFocus = lambda: moved.append(True)
    try:
        dialog.query.SetValue("needle")
        dialog.find()
        dialog.query.SetValue("needle and more")  # still typing when it ends
        runs.finish()
        assert moved == [] and dialog.results.GetCount() == 2
        dialog.query.SetValue("needle")
        dialog.find()
        runs.finish()
        assert moved == [True]  # words unchanged: focus goes to the first result
    finally:
        dialog.Destroy()


def test_an_empty_box_searches_nothing(wx_app, tmp_path) -> None:
    said: list[str] = []
    runs = _Later()
    dialog = _dialog(tmp_path, said, run=runs)
    try:
        dialog.find()
        assert said == ["Type the words to find first."] and runs.jobs == []
    finally:
        dialog.Destroy()


def test_it_runs_in_the_background_says_progress_and_escape_stops_it(wx_app, tmp_path) -> None:
    for number in range(3):
        _saved(tmp_path, (f"needle {number}", f"needle answer {number}"))
    said: list[str] = []
    runs = _Later()
    dialog = _dialog(tmp_path, said, run=runs)
    try:
        dialog.query.SetValue("needle")
        dialog.find()
        assert dialog.searching and dialog._find.GetLabel() == "&Stop"
        assert dialog._timer.IsRunning()  # the ten-second progress sentence
        assert dialog._timer.GetInterval() == 10_000
        dialog._progress = (2, 3)
        dialog.say_progress()
        assert said[-1] == "Searching 3 conversations. 2 done."

        event = SimpleNamespace(
            GetKeyCode=lambda: wx.WXK_ESCAPE, HasAnyModifiers=lambda: False, skipped=False
        )
        event.Skip = lambda: setattr(event, "skipped", True)
        dialog._on_key(event)
        assert event.skipped is False  # Escape stopped the search; the window stays

        runs.finish()  # the worker sees the stop before its first file
        assert said[-1] == "Stopped after 0 of 3 conversations. 0 matches so far."
        assert not dialog.searching and not dialog._timer.IsRunning()
        dialog._on_key(event)
        assert event.skipped is True  # with nothing running, Escape closes
    finally:
        dialog.Destroy()


def test_enter_opens_the_conversation_on_the_matching_message_and_branch(wx_app, tmp_path) -> None:
    session = _saved(tmp_path, ("First", "First answer"))
    root = session.current_turn_id
    session = store.record_exchange(session, "Plan A", "Plan A uses sqlite.", directory=tmp_path)
    session = store.branch_from(session, root)
    session = store.record_exchange(session, "Plan B", "Plan B uses postgres.", directory=tmp_path)
    said: list[str] = []
    dialog = _dialog(tmp_path, said)
    ended: list[int] = []
    dialog.EndModal = ended.append  # not shown modally here
    try:
        dialog.query.SetValue("sqlite")
        dialog.find()
        dialog.open_current()
        assert ended == [wx.ID_OK]
        opened, index = dialog.chosen
        assert [turn.text for turn in store.current_path(opened)][-1] == "Plan A uses sqlite."
        assert index == 3
    finally:
        dialog.Destroy()


def test_a_conversation_deleted_since_the_search_is_said_not_opened(wx_app, tmp_path) -> None:
    session = _saved(tmp_path, ("needle", "needle answer"))
    said: list[str] = []
    dialog = _dialog(tmp_path, said)
    try:
        dialog.query.SetValue("needle")
        dialog.find()
        store.delete_session(session.session_id, directory=tmp_path)
        dialog.open_current()
        assert dialog.chosen is None
        assert said[-1] == "That conversation is no longer saved. Nothing was opened."
    finally:
        dialog.Destroy()


def test_the_last_search_is_there_for_ten_minutes_then_gone(wx_app, tmp_path) -> None:
    _saved(tmp_path, ("needle", "needle answer"))
    cache = ResultCache()
    clock = [1000.0]
    first = _dialog(tmp_path, [], cache=cache, clock=lambda: clock[0])
    try:
        first.query.SetValue("needle")
        first.find()
    finally:
        first.Destroy()

    clock[0] += KEEP_SECONDS - 1
    said: list[str] = []
    again = _dialog(tmp_path, said, cache=cache, clock=lambda: clock[0])
    try:
        assert again.query.GetValue() == "needle"
        assert "needle answer" in again.results.GetString(1)
        assert said == []  # focus is on the results: the reader reads them
    finally:
        again.Destroy()

    clock[0] += 2
    late = _dialog(tmp_path, [], cache=cache, clock=lambda: clock[0])
    try:
        assert late.query.GetValue() == "" and late.results.GetString(0) == "No results yet."
    finally:
        late.Destroy()


def test_every_control_has_its_help(wx_app, tmp_path) -> None:
    dialog = _dialog(tmp_path, [])
    try:
        for control in (dialog.query, dialog.results, dialog._find, dialog._open):
            assert control.GetHelpText()
    finally:
        dialog.Destroy()


# -- from the conversation window both editors share ------------------------------ #


class _Service:
    own_key_active = False

    def __init__(self) -> None:
        self.limits = GatewayLimits(max_input_tokens=3000)

    def unavailable_reason(self, _feature: str = "") -> str:
        return ""

    def converse(self, prompt, chunks, history, *, on_done, on_error, **_kw) -> None:  # noqa: ANN001
        on_done("A reply.", None, 0)


def test_the_conversation_window_opens_the_found_message(wx_app, tmp_path, monkeypatch) -> None:
    from quill.ui import hosted_ai_find_chats
    from quill.ui.hosted_ai_chat import AiChatFrame

    session = _saved(tmp_path, ("First", "First answer"), ("Second", "The needle is here."))
    said: list[str] = []
    frame = AiChatFrame(None, _Service(), announce=said.append, store=tmp_path)
    try:

        def pick(dialog: Any, _title: str) -> int:
            dialog._run = _now
            dialog.query.SetValue("needle")
            dialog.find()
            dialog.EndModal = lambda _code: None
            dialog.open_current()
            return wx.ID_OK

        monkeypatch.setattr(hosted_ai_find_chats, "show_modal_dialog", pick)
        said.clear()
        frame._find_in_saved()

        assert [turn.text for turn in frame._conversation.turns][-1] == "The needle is here."
        assert frame._session.session_id == session.session_id
        control = frame._transcript
        _ok, column, line = control.PositionToXY(control.GetInsertionPoint())
        assert column == 0 and control.GetLineText(line) == "AI: The needle is here."
        assert frame._list_position == 3
        assert said[-1] == f"Opened {session.title}, on message 4 of 4."
        assert sum("Opened" in line for line in said) == 1  # said once, not twice
        # Coming back within ten minutes finds the same search waiting.
        seen: list[str] = []
        monkeypatch.setattr(
            hosted_ai_find_chats,
            "show_modal_dialog",
            lambda dialog, _t: seen.append(dialog.query.GetValue()) or wx.ID_CANCEL,
        )
        frame._find_in_saved()
        assert seen == ["needle"]
    finally:
        frame.Destroy()


def test_a_window_with_no_store_has_no_find_button(wx_app) -> None:
    from quill.ui.hosted_ai_chat import AiChatFrame

    frame = AiChatFrame(None, _Service(), announce=lambda _t: None)
    try:
        labels = [
            c.GetLabel() for c in frame.GetChildren()[0].GetChildren() if isinstance(c, wx.Button)
        ]
        assert not any("Find in Saved" in label for label in labels)
    finally:
        frame.Destroy()
