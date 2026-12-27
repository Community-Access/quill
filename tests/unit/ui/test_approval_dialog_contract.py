"""The approval contract, held for every dialog that asks an agent task's question (#2541).

The rules are written in ``quill/ui/agent_approval.py``. Each test here runs
over all three dialogs -- Allow This Step?, Run This Command? and Review
Changes -- which QUILL and QUILL Lite both open from the shared task windows:

1. Enter in a read-only field never answers; it says where to go.
2. Escape, the close box and Answer later leave the question open.
3. Waiting never approves, and the default is never an Allow.
4. Every answer has its own access key.

The keys are delivered the way wx delivers them: a ``EVT_CHAR_HOOK`` event
whose object is the focused control, processed by the dialog before any control
sees it. A consumed event is one the default button never receives.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

wx = pytest.importorskip("wx")

from quill.core.ai import agent_task_words as task_words  # noqa: E402
from quill.core.ai import project_task_words as project_words  # noqa: E402
from quill.core.ai.approvals import ApprovalChoice  # noqa: E402
from quill.core.ai.change_set import ChangeSet  # noqa: E402
from quill.core.ai.command_runner import assess_command  # noqa: E402
from quill.core.ai.family_tools import FamilyTool  # noqa: E402
from quill.core.ai.permissions import PermissionCategory, RiskLevel  # noqa: E402
from quill.ui.agent_approval import (  # noqa: E402
    LATER,
    ApprovalDialog,
    ask_approval,
    is_read_only_field,
)


def _changes() -> ChangeSet:
    changes = ChangeSet()
    changes.propose_edit("cli.py", "a\nb\n", "A\nb\n", "Capitalise.")
    return changes


def _approval(said: list[str], _tmp: Path) -> Any:
    return ApprovalDialog(None, "Replace the selection with 12 words.", said.append)


def _command(said: list[str], tmp: Path) -> Any:
    from quill.ui.project_command_dialog import CommandApprovalDialog

    return CommandApprovalDialog(None, assess_command("pytest -q", tmp), "Run pytest.", said.append)


def _warned_command(said: list[str], tmp: Path) -> Any:
    from quill.ui.project_command_dialog import CommandApprovalDialog

    risky = assess_command("pip install requests", tmp)
    return CommandApprovalDialog(None, risky, "Install requests.", said.append)


def _review(said: list[str], _tmp: Path) -> Any:
    from quill.ui.project_review_dialog import ProjectReviewDialog

    return ProjectReviewDialog(None, _changes(), said.append)


_DIALOGS = [
    pytest.param(_approval, task_words.APPROVAL_ENTER_HINT, id="allow-this-step"),
    pytest.param(_command, task_words.APPROVAL_ENTER_HINT, id="run-this-command"),
    pytest.param(_warned_command, task_words.APPROVAL_ENTER_HINT, id="run-a-warned-command"),
    pytest.param(_review, project_words.REVIEW_ENTER_HINT, id="review-changes"),
]

#: Button ids that allow, run or write something.
_ALLOWING = (wx.ID_OK, wx.ID_YES)


def _controls(dialog: Any) -> list[Any]:
    found: list[Any] = []
    pending = list(dialog.GetChildren())
    while pending:
        child = pending.pop()
        found.append(child)
        pending.extend(child.GetChildren())
    return found


def _press(dialog: Any, focused: Any, key: int, **modifiers: bool) -> Any:
    event = wx.KeyEvent(wx.wxEVT_CHAR_HOOK)
    event.SetKeyCode(key)
    event.SetEventObject(focused)
    event.SetShiftDown(modifiers.get("shift", False))
    event.SetControlDown(modifiers.get("ctrl", False))
    handled = dialog.GetEventHandler().ProcessEvent(event)
    return SimpleNamespace(consumed=bool(handled) and not event.GetSkipped())


@pytest.fixture
def clicks(monkeypatch):
    """Every button press and every EndModal on any dialog built in the test."""
    seen: list[int] = []
    monkeypatch.setattr(wx.Dialog, "EndModal", lambda _self, code: seen.append(code))
    return seen


@pytest.mark.parametrize(("build", "hint"), _DIALOGS)
@pytest.mark.parametrize("key", [wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER])
@pytest.mark.parametrize("modifiers", [{}, {"shift": True}, {"ctrl": True}])
def test_enter_in_a_read_only_field_answers_nothing_and_says_where_to_go(
    wx_session_app: Any, tmp_path: Path, clicks, build, hint, key, modifiers
) -> None:
    said: list[str] = []
    dialog = build(said, tmp_path)
    try:
        dialog.Bind(wx.EVT_BUTTON, lambda e: clicks.append(e.GetId()))
        fields = [c for c in _controls(dialog) if is_read_only_field(c)]
        assert fields, "the dialog shows what will happen in a read-only field"
        for field in fields:
            said.clear()
            pressed = _press(dialog, field, key, **modifiers)
            assert pressed.consumed  # wx never hands it to a default button
            assert said == [hint]
        assert clicks == []  # nothing was allowed, run, written or refused
    finally:
        dialog.Destroy()


@pytest.mark.parametrize(("build", "hint"), _DIALOGS)
def test_other_keys_and_enter_on_a_button_are_left_alone(
    wx_session_app: Any, tmp_path: Path, clicks, build, hint
) -> None:
    said: list[str] = []
    dialog = build(said, tmp_path)
    try:
        field = next(c for c in _controls(dialog) if is_read_only_field(c))
        button = dialog.FindWindow(wx.ID_CANCEL)
        assert not _press(dialog, field, wx.WXK_TAB).consumed
        assert not _press(dialog, field, wx.WXK_DOWN).consumed
        assert not _press(dialog, button, wx.WXK_RETURN).consumed  # a button's own Enter
        assert said == []
    finally:
        dialog.Destroy()


@pytest.mark.parametrize(("build", "hint"), _DIALOGS)
def test_escape_is_answer_later_and_the_default_is_never_an_allow(
    wx_session_app: Any, tmp_path: Path, build, hint
) -> None:
    dialog = build([], tmp_path)
    try:
        assert dialog.GetEscapeId() == wx.ID_CANCEL
        later = dialog.FindWindow(wx.ID_CANCEL)
        assert later is not None and later.GetLabelText() == "Answer later"
        default = dialog.GetDefaultItem()
        assert default is None or default.GetId() not in _ALLOWING
        focus = wx.Window.FindFocus()
        assert focus is None or not isinstance(focus, wx.Button)  # never opens on an answer
    finally:
        dialog.Destroy()


@pytest.mark.parametrize(("build", "hint"), _DIALOGS)
def test_every_answer_has_its_own_key_and_no_field_is_secret(
    wx_session_app: Any, tmp_path: Path, build, hint
) -> None:
    dialog = build([], tmp_path)
    try:
        keys: list[str] = []
        for control in _controls(dialog):
            if isinstance(control, wx.Button):
                label = control.GetLabel()
                assert "&" in label, f"{label!r} has no access key"
                keys.append(label[label.index("&") + 1].lower())
            if isinstance(control, wx.TextCtrl):
                assert not control.GetWindowStyleFlag() & wx.TE_PASSWORD
        assert len(keys) == len(set(keys)), keys
    finally:
        dialog.Destroy()


# -- what each closing code means to the caller ------------------------------------ #


def _answering(monkeypatch, module: Any, code: int) -> None:
    monkeypatch.setattr(module, "show_modal_dialog", lambda *_a, **_k: code)


@pytest.mark.parametrize(
    ("code", "answer"),
    [
        (wx.ID_OK, ApprovalChoice.ONCE),
        (wx.ID_YES, ApprovalChoice.TASK),
        (wx.ID_NO, ApprovalChoice.DENY),
        (wx.ID_CANCEL, LATER),  # Escape, Answer later
        (wx.ID_CLOSE, LATER),  # anything unexpected is never an Allow
        (0, LATER),
    ],
)
def test_only_its_own_button_gives_an_approval_answer(
    wx_session_app: Any, monkeypatch, code: int, answer: Any
) -> None:
    import quill.ui.agent_approval as module

    _answering(monkeypatch, module, code)
    assert ask_approval(None, "Bold the heading.") == answer


@pytest.mark.parametrize(
    ("code", "plain", "warned"),
    [
        (wx.ID_OK, "once", "once"),
        (wx.ID_YES, "always", "deny"),  # a warned command can never be always allowed
        (wx.ID_NO, "deny", "deny"),
        (wx.ID_CANCEL, LATER, LATER),
        (0, LATER, LATER),
    ],
)
def test_only_its_own_button_gives_a_command_answer(
    wx_session_app: Any, monkeypatch, tmp_path: Path, code: int, plain: str, warned: str
) -> None:
    import quill.ui.project_command_dialog as module

    _answering(monkeypatch, module, code)
    assert module.ask_command(None, assess_command("pytest -q", tmp_path), "Run.") == plain
    risky = assess_command("pip install requests", tmp_path)
    assert module.ask_command(None, risky, "Install.") == warned


def test_closing_the_review_decides_nothing_and_keeps_every_mark(
    wx_session_app: Any, monkeypatch
) -> None:
    import quill.ui.project_review_dialog as module

    changes = _changes()
    _answering(monkeypatch, module, wx.ID_CANCEL)
    assert module.review_project_changes(None, changes) == LATER
    assert changes.files[0].result_text() == "A\nb\n"  # still taken: nothing was rejected
    _answering(monkeypatch, module, wx.ID_NO)
    assert module.review_project_changes(None, changes) is False
    assert changes.files[0].result_text() == "a\nb\n"
    _answering(monkeypatch, module, wx.ID_OK)
    assert module.review_project_changes(None, _changes()) is True


# -- answer later, in the task windows ---------------------------------------------- #


class _Request:
    """An approval question the worker is waiting on."""

    def __init__(self, summary: str = "Bold the heading.") -> None:
        self.summary = summary
        self.answers: list[Any] = []

    @property
    def answered(self) -> bool:
        return bool(self.answers)

    def answer(self, choice: Any) -> None:
        if not self.answers:
            self.answers.append(choice)


def _task_window(said: list[str]) -> Any:
    from quill.ui.agent_window import AgentTaskHooks, AgentWindow

    hooks = AgentTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _h: None,
        make_host=lambda _b, _n: None,
    )
    window = AgentWindow(None, hooks)
    window._running = True  # a turn is under way and has just asked
    return window


def test_answer_later_leaves_the_question_open_until_answer_question(
    wx_session_app: Any, monkeypatch
) -> None:
    import quill.ui.agent_window as module

    said: list[str] = []
    replies: list[Any] = [LATER, LATER, ApprovalChoice.ONCE]
    asked: list[str] = []
    monkeypatch.setattr(
        module, "ask_approval", lambda _p, summary: asked.append(summary) or replies.pop(0)
    )
    window = _task_window(said)
    request = _Request()
    try:
        assert not window.answer_button.IsEnabled()
        window._present(request)

        assert request.answers == []  # neither allowed nor refused
        assert said == [task_words.QUESTION_KEPT]
        assert window.status.GetValue().endswith("Waiting for your answer.")
        assert window.answer_button.IsEnabled()

        window.answer_question()  # asked again, left for later again
        assert request.answers == [] and len(asked) == 2 and window.answer_button.IsEnabled()
        # Its row in the queue of what is waiting is one row, still waiting (#2576).
        assert [item.state for item in window.pending.items()] == ["waiting"]
        replies.insert(0, LATER)
        window.answer_pending(window.pending.items()[0])  # Agent Activity's Answer asks it again
        assert len(asked) == 3 and request.answers == []

        window.answer_question()
        assert request.answers == [ApprovalChoice.ONCE] and len(asked) == 4
        assert [item.state for item in window.pending.items()] == ["answered"]
        assert not window.answer_button.IsEnabled()
        window.answer_question()
        assert said[-1] == task_words.NO_QUESTION_WAITING and len(asked) == 4
    finally:
        window._running = False
        window.Destroy()


def test_stop_answers_a_question_left_for_later_dont_allow(
    wx_session_app: Any, monkeypatch
) -> None:
    import quill.ui.agent_window as module

    monkeypatch.setattr(module, "ask_approval", lambda _p, _s: LATER)
    said: list[str] = []
    window = _task_window(said)
    answers: list[Any] = []
    try:
        import threading

        queued: list[Any] = []
        window._approval.thread_bridge._post = queued.append

        def unexpected_handler(_args):
            pytest.fail("Stop must never invoke the proposed mutation")

        tool = FamilyTool(
            "doc.replace_selection",
            "Delete the heading",
            unexpected_handler,
            category=PermissionCategory.MODIFY_SELECTION,
            risk=RiskLevel.MEDIUM,
            mutating=True,
        )
        worker = threading.Thread(
            target=lambda: answers.append(window._approval.ask(tool, "Delete the heading")),
            daemon=True,
        )
        worker.start()
        for _ in range(500):
            if queued:
                break
            threading.Event().wait(0.01)
        queued[0]()  # the dialog opens and is answered "later"
        assert answers == [] and window.answer_button.IsEnabled()

        window._runner = SimpleNamespace(cancel=lambda: None)
        window.stop()
        worker.join(5)

        assert answers == [ApprovalChoice.DENY]
        assert not window.answer_button.IsEnabled()
        window.answer_question()  # nothing is left to ask, and no dialog opens
        assert said[-1] == task_words.NO_QUESTION_WAITING
    finally:
        window._running = False
        window.Destroy()


def test_a_question_closed_outside_a_running_task_is_refused_not_kept(
    wx_session_app: Any, monkeypatch
) -> None:
    import quill.ui.agent_window as module

    monkeypatch.setattr(module, "ask_approval", lambda _p, _s: LATER)
    window = _task_window([])
    window._running = False
    request = _Request()
    try:
        window._present(request)
        assert request.answers == [ApprovalChoice.DENY]  # closing never allows
    finally:
        window.Destroy()


def _project_window(said: list[str]) -> Any:
    from quill.ui.project_task_window import ProjectTaskHooks, ProjectTaskWindow

    hooks = ProjectTaskHooks(
        announce=said.append,
        connection="copilot",
        make_runner=lambda _a, _u: None,
        make_host=lambda _b, _n: None,
        project="proj",
    )
    window = ProjectTaskWindow(None, hooks)
    window._running = True
    return window


def test_a_command_question_left_for_later_runs_nothing_until_it_is_answered(
    wx_session_app: Any,
) -> None:
    from quill.ui.project_task_window import _Waiting

    said: list[str] = []
    window = _project_window(said)
    replies = [LATER, "once"]
    waiting = _Waiting(lambda: replies.pop(0), "deny")
    try:
        window._ask_now(waiting)
        assert not waiting.future.done()  # not run, not refused
        assert said == [task_words.QUESTION_KEPT] and window.answer_button.IsEnabled()
        assert "Waiting for your answer" in window.status.GetValue()

        window.answer_question()
        assert waiting.future.result(1) == "once"
        assert not window.answer_button.IsEnabled()
    finally:
        window._running = False
        window.Destroy()


def test_review_changes_opens_from_the_task_and_later_then_stop_writes_nothing(
    wx_session_app: Any, wx_call_after: Any, monkeypatch
) -> None:
    """The window hands the review its announcer; left for later, then Stop: rejected."""
    import threading

    import quill.ui.project_review_dialog as review

    queue: list[tuple[Any, tuple[Any, ...]]] = []
    wx_call_after(lambda fn, *args: queue.append((fn, args)))  # run on this thread, below
    said: list[str] = []
    window = _project_window(said)
    monkeypatch.setattr(window, "IsActive", lambda: True)
    opened: list[Any] = []

    class _Dialog:
        def __init__(self, parent: Any, changes: Any, announce: Any) -> None:
            announce("ready")  # the dialog speaks through the window's own service
            opened.append(parent)

        def Destroy(self) -> None: ...

    monkeypatch.setattr(review, "ProjectReviewDialog", _Dialog)
    monkeypatch.setattr(review, "show_modal_dialog", lambda *_a, **_k: wx.ID_CANCEL)
    changes = _changes()
    results: list[bool] = []
    worker = threading.Thread(target=lambda: results.append(window.ui.review(changes)), daemon=True)
    try:
        worker.start()
        for _ in range(500):
            if queue:
                break
            threading.Event().wait(0.01)
        fn, args = queue.pop(0)
        fn(*args)  # the UI thread takes the question
        assert opened == [window] and said[0] == "ready"
        worker.join(0.3)
        assert results == []  # left for later: the turn is still waiting
        assert changes.files[0].result_text() == "A\nb\n"

        window._runner = SimpleNamespace(cancel=lambda: None)
        window.stop()
        worker.join(5)
        assert results == [False]
        assert changes.files[0].result_text() == "a\nb\n"  # nothing will be written
    finally:
        window._running = False
        window.Destroy()
