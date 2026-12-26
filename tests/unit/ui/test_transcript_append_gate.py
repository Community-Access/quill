"""GATE-APPEND: adding to the transcript never moves the reader (#2611).

Re-announcing the row being read, or a caret that jumps as text streams in, is
the bug class that breaks an agent window for a screen-reader user. This gate
holds the shared task windows -- Do a Document Task, an app's task and Do a
Project Task, which QUILL and QUILL Lite both open -- and Review Changes to
three properties:

- **The caret and the selection stay put.** 200 rows are appended through
  every path that adds to the conversation while a caret, and then a
  selection, is parked mid-document.
- **Appending announces nothing.** Zero calls to the announcement service
  from the append paths. (A distinct problem or the turn's outcome is spoken
  by its own path, which is not an append.)
- **Nothing is rebuilt.** The conversation is only ever appended to, and
  Review Changes updates its rows in place: the list is never cleared or
  refilled, its selection never moves, and no selection event fires -- on a
  native list, setting the selection from code is what the reader speaks.

The static half reads the source: any new call that could rebuild the
conversation (``SetValue``, ``Clear``, ``Remove``, ``Replace``,
``ShowPosition``) fails until it is reviewed here.

Idea informed by Blind Pilot (serrebidev, MIT; list rebuilds re-announcing the
row being read) and Visual Studio Code (Microsoft, MIT; the Accessible View
caret jumping while streaming). Re-implemented; no code copied.
"""

from __future__ import annotations

import ast
import inspect
from pathlib import Path
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai.events import AgentEvent, AgentEventKind  # noqa: E402

ROWS = 200


def _document_window(said: list[str]) -> Any:
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    return AgentWindow(None, _hooks(AgentTaskHooks, said))


def _app_window(said: list[str]) -> Any:
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    return AgentWindow(None, _hooks(AgentTaskHooks, said, title="Find and Record"))


def _project_window(said: list[str]) -> Any:
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

    return ProjectTaskWindow(None, _hooks(ProjectTaskHooks, said, project="proj"))


def _hooks(kind: Any, said: list[str], **extra: Any) -> Any:
    return kind(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _h: None,
        make_host=lambda _b, _n: None,
        **extra,
    )


_WINDOWS = [
    pytest.param(_document_window, id="document-task"),
    pytest.param(_app_window, id="app-task"),
    pytest.param(_project_window, id="project-task"),
]

_QUIET_STEPS = (
    AgentEventKind.AGENT_THINKING_SUMMARY,
    AgentEventKind.TOOL_CALL_REQUESTED,
    AgentEventKind.TOOL_CALL_COMPLETED,
    AgentEventKind.PATCH_APPLIED,
)


def _append_every_way(window: Any, index: int, tmp_path: Path) -> None:
    """One row through each path that adds to the conversation."""
    window._write(f"Row {index}, written directly.")
    kind = _QUIET_STEPS[index % len(_QUIET_STEPS)]
    window._on_event(AgentEvent(kind, f"Step {index} of the task."))
    window._on_event(AgentEvent(AgentEventKind.AGENT_TEXT_DELTA, f"Streamed {index}, "))
    window._on_event(AgentEvent(AgentEventKind.AGENT_TEXT_DELTA, "in two pieces."))
    window._flush_reply()
    if hasattr(window, "command_finished"):  # the project window's own paths
        window.write(f"A note from the task, {index}.")
        window.command_finished(f"Command {index} finished.", tmp_path / "out.txt", True)


@pytest.mark.parametrize("build", _WINDOWS)
@pytest.mark.parametrize(
    "park",
    [
        pytest.param(lambda t: t.SetInsertionPoint(40), id="caret-mid-document"),
        pytest.param(lambda t: t.SetSelection(25, 60), id="selection-mid-document"),
        pytest.param(lambda t: t.SetInsertionPoint(0), id="caret-at-the-top"),
    ],
)
def test_appending_200_rows_moves_nothing_and_says_nothing(
    wx_session_app: Any, tmp_path: Path, monkeypatch, build: Any, park: Any
) -> None:
    said: list[str] = []
    window = build(said)
    try:
        for line in range(6):
            window._write(f"Earlier line {line} of the conversation, long enough to park in.")
        transcript = window.transcript
        park(transcript)
        parked = (transcript.GetSelection(), transcript.GetInsertionPoint())
        before = transcript.GetValue()
        focus = wx.Window.FindFocus()
        rebuilt: list[str] = []
        for name in ("SetValue", "ChangeValue", "Clear", "Remove", "Replace"):
            monkeypatch.setattr(
                transcript, name, lambda *_a, _n=name, **_k: rebuilt.append(_n), raising=False
            )

        for index in range(ROWS):
            _append_every_way(window, index, tmp_path)

        assert (transcript.GetSelection(), transcript.GetInsertionPoint()) == parked
        assert said == []  # zero announcements from the append paths
        assert rebuilt == []  # appended to, never rebuilt
        after = transcript.GetValue()
        assert after.startswith(before)  # what was being read is untouched
        assert f"Row {ROWS - 1}, written directly." in after
        assert f"Streamed {ROWS - 1}, in two pieces." in after
        assert wx.Window.FindFocus() is focus  # and focus was never taken
    finally:
        window.Destroy()


_REBUILDERS = {"SetValue", "ChangeValue", "Clear", "Remove", "Replace", "ShowPosition", "Cut"}
#: The only places allowed to move the conversation's caret: the person asked.
_MAY_MOVE_CARET = {"_append_classic": {"SetSelection"}, "_go_to": {"SetInsertionPoint", "SetFocus"}}


def _transcript_calls(module: Any) -> list[tuple[str, str]]:
    """``(function, method)`` for every ``self.transcript.<method>(...)`` in *module*."""
    found: list[tuple[str, str]] = []
    for function in ast.walk(ast.parse(inspect.getsource(module))):
        if not isinstance(function, ast.FunctionDef):
            continue
        for node in ast.walk(function):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Attribute)
                and node.func.value.attr == "transcript"
            ):
                found.append((function.name, node.func.attr))
    return found


def test_no_code_in_the_task_windows_can_rebuild_or_move_the_conversation() -> None:
    from quill.ui import (
        agent_approval,
        agent_window,
        agent_window_notices,
        agent_window_queue,
        project_task_window,
    )

    modules = (
        agent_window,
        agent_window_notices,
        agent_window_queue,
        agent_approval,
        project_task_window,
    )
    calls: list[tuple[str, str]] = []
    for module in modules:
        calls.extend(_transcript_calls(module))
    assert ("_append_classic", "AppendText") in calls  # the one way text is added
    assert [c for c in calls if c[1] in _REBUILDERS] == []
    movers = {"SetSelection", "SetInsertionPoint", "SetInsertionPointEnd", "SetFocus"}
    for function, method in calls:
        if method in movers:
            assert method in _MAY_MOVE_CARET.get(function, set()), (function, method)
    appenders = {function for function, method in calls if method == "AppendText"}
    assert appenders == {"_append_classic"}  # every append goes through the path that restores


# -- Review Changes: rows update in place ------------------------------------------ #


def _many_changes(files: int = 20, hunks: int = 10) -> Any:
    from quill.core.ai.change_set import ChangeSet

    changes = ChangeSet()
    for number in range(files):
        old = "".join(f"line {n}\n" for n in range(hunks * 12))
        new = "".join(f"LINE {n}\n" if n % 12 == 0 else f"line {n}\n" for n in range(hunks * 12))
        changes.propose_edit(f"src/file_{number}.py", old, new, "Capitalise.")
    return changes


def test_marking_200_changes_never_rebuilds_the_list_or_moves_what_is_being_read(
    wx_session_app: Any, monkeypatch
) -> None:
    from quill.ui.project_review_dialog import ProjectReviewDialog

    changes = _many_changes()
    assert sum(len(f.hunks) for f in changes.files) >= ROWS
    dialog = ProjectReviewDialog(None, changes, lambda _text: None)
    try:
        parked_file = 7
        dialog.files.SetSelection(parked_file)
        dialog._select_file(parked_file)
        events: list[int] = []
        dialog.files.Bind(wx.EVT_LISTBOX, lambda e: events.append(e.GetSelection()))
        rebuilt: list[str] = []
        for name in ("Set", "Clear", "Append", "Insert", "Delete", "SetItems"):
            monkeypatch.setattr(
                dialog.files, name, lambda *_a, _n=name, **_k: rebuilt.append(_n), raising=False
            )
        rewritten: list[int] = []
        set_string = dialog.files.SetString
        monkeypatch.setattr(
            dialog.files,
            "SetString",
            lambda index, text: (rewritten.append(index), set_string(index, text))[1],
        )
        count = dialog.files.GetCount()

        marked = 0
        for number, change in enumerate(changes.files):
            if number == parked_file:
                continue  # the row being read: its own words do not change
            for hunk in change.hunks:  # rows change everywhere else, as marks are made
                hunk.accepted = not hunk.accepted
                dialog._refresh_rows()
                marked += 1
        assert marked >= ROWS - 20

        assert rebuilt == []  # each row was rewritten in place
        assert parked_file not in rewritten  # and the row being read never was
        assert len(rewritten) == marked  # one row per mark: the one whose words changed
        assert events == []  # no selection event reached the reader
        assert dialog.files.GetSelection() == parked_file
        assert dialog.files.GetCount() == count
        assert dialog.files.GetString(0).endswith("not taken")
    finally:
        dialog.Destroy()


def test_accepting_a_change_leaves_the_caret_where_the_details_are_being_read(
    wx_session_app: Any,
) -> None:
    from quill.ui.project_review_dialog import ProjectReviewDialog

    said: list[str] = []
    dialog = ProjectReviewDialog(None, _many_changes(files=2, hunks=3), said.append)
    try:
        text = dialog.details.GetValue()
        dialog.details.SetInsertionPoint(len(text) // 2)
        parked = dialog.details.GetInsertionPoint()

        dialog._mark(False)  # Reject while reading the change
        assert "Rejected." in dialog.details.GetValue()
        assert dialog.details.GetInsertionPoint() == parked
        dialog._mark(True)

        assert dialog.details.GetValue() == text
        assert dialog.details.GetInsertionPoint() == parked
        assert said == ["Change 1 rejected.", "Change 1 accepted."]  # the outcome, once each
        dialog._step(1)  # asking for the next change is what moves the details
        assert dialog.details.GetValue() != text and dialog.details.GetInsertionPoint() == 0
    finally:
        dialog.Destroy()


def test_hosted_classic_append_preserves_selection_and_never_rebuilds(wx_session_app, monkeypatch):
    """Exercise the other shared editor entry point, not a substitute widget."""
    from quill.ui.hosted_ai_chat import AiChatFrame
    from tests.unit.ui.test_hosted_ai_chat import _Service

    frame = AiChatFrame(None, _Service(), announce=lambda _text: None)
    try:
        frame._conversation.add("user", "An earlier question.")
        frame._conversation.add("assistant", "An earlier answer to park inside.")
        frame._transcript.SetSelection(4, 9)
        selection = frame._transcript.GetSelection()
        rebuilt = []
        monkeypatch.setattr(frame._transcript, "SetValue", lambda *_: rebuilt.append(True))
        for i in range(200):
            frame._conversation.add("user", f"Question {i}")
            frame._conversation.add("assistant", f"Answer {i}")
        assert frame._transcript.GetSelection() == selection
        assert not rebuilt
        assert frame._transcript.GetValue().endswith("AI: Answer 199")
    finally:
        frame.Destroy()
