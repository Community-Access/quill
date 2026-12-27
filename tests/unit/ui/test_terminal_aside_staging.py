"""Terminal /btw stages the actual Aside dialog, never sends from the main draft."""

from __future__ import annotations

import os
import sys
from types import MethodType, SimpleNamespace

import pytest
import wx

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.agent_terminal_commands import SlashCommand, parse_slash
from quill.core.ai.aside import AsideHistory
from quill.core.ai.conversation_model import ConversationModel, RecordKind
from quill.core.ai.hosted_chat import Conversation
from quill.ui import agent_terminal_aside as staging
from quill.ui.agent_terminal_dispatch import available_commands, dispatch_command


class Composer:
    def __init__(self, text):
        self.value = text
        self.selection = (2, 5)

    def GetValue(self):
        return self.value

    def GetSelection(self):
        return self.selection

    def SetValue(self, _):
        pytest.fail("The main composer must not be changed")

    ChangeValue = SetValue

    def SetSelection(self, *_):
        pytest.fail("The main selection must not be changed")


def _task(text="/btw Explain the result."):
    from quill.ui.agent_window_replies import AgentRepliesMixin

    model = ConversationModel()
    model.start_turn("Do it")
    model.append(RecordKind.ANSWER, "Prior reply")
    model.finish("done")
    composer = Composer(text)
    runner = SimpleNamespace(harness=object(), registry=object())
    staged, said = [], []
    window = SimpleNamespace(
        _model=model,
        _runner=runner,
        instruction=composer,
        transcript=SimpleNamespace(GetValue=lambda: "Prior task transcript"),
        ask_aside=lambda **kwargs: staged.append(kwargs),
    )
    window.stage_terminal_aside = MethodType(AgentRepliesMixin.stage_terminal_aside, window)
    host = SimpleNamespace(
        window=window,
        model=model,
        look=SimpleNamespace(look="terminal"),
        _closed=False,
        _composer=lambda: composer,
        _announce=said.append,
    )
    window._views = host
    return host, composer, staged, said


def _chat(text="/btw Explain the chat."):
    from quill.ui.hosted_ai_chat_more import ChatMoreMixin

    conversation = Conversation()
    conversation.add("user", "Earlier question")
    conversation.add("assistant", "Earlier answer")
    model = conversation.model
    composer = Composer(text)
    staged, said = [], []
    window = SimpleNamespace(
        _conversation=conversation,
        _service=object(),
        _message=composer,
        _ask_aside=lambda **kwargs: staged.append(kwargs),
    )
    window.stage_terminal_aside = MethodType(ChatMoreMixin.stage_terminal_aside, window)
    host = SimpleNamespace(
        window=window,
        model=model,
        look=SimpleNamespace(look="terminal"),
        _closed=False,
        _composer=lambda: composer,
        _announce=said.append,
    )
    window._views = host
    return host, composer, staged, said


@pytest.mark.parametrize(
    "text,starter", [("/btw", ""), ("/btw Explain the result.", "Explain the result.")]
)
def test_actual_task_alias_preserves_draft_and_stages_once(monkeypatch, text, starter):
    host, composer, staged, _ = _task(text)
    monkeypatch.setattr(staging, "_modal_open", lambda: False)
    before = host.model.turns
    intent = parse_slash(text)
    assert intent.command is SlashCommand.ASIDE and not intent.error
    assert SlashCommand.ASIDE in available_commands(host.window)
    dispatch_command(host, composer, intent)
    assert len(staged) == 1 and staged[0]["starter"] == starter
    assert staged[0]["review_current"]()
    assert composer.GetValue() == text and composer.GetSelection() == (2, 5)
    assert host.model.turns == before
    host.window._runner.registry = object()
    assert not staged[0]["review_current"]()


def test_chat_alias_keeps_exact_conversation_and_context(monkeypatch):
    host, composer, staged, _ = _chat()
    monkeypatch.setattr(staging, "_modal_open", lambda: False)
    dispatch_command(host, composer, parse_slash(composer.GetValue()))
    assert len(staged) == 1 and staged[0]["starter"] == "Explain the chat."
    valid = staged[0]["review_current"]
    assert valid() and composer.GetSelection() == (2, 5)
    host.window._conversation.excerpts.append("Unexpected added context")
    assert not valid()
    host.window._conversation.excerpts.clear()
    assert valid()
    host.window._presentation_policy = Presenting(enabled=True)
    assert not valid()


def test_alias_refuses_nonterminal_multiline_pending_modal_and_stale_composer(monkeypatch):
    host, composer, staged, _ = _task()
    monkeypatch.setattr(staging, "_modal_open", lambda: False)
    assert parse_slash("Explain /btw this") is None
    assert parse_slash("//btw this") is None
    assert parse_slash("/btw question\nmore").error
    assert SlashCommand.ASIDE not in available_commands(SimpleNamespace(ask_aside=lambda: None))
    assert SlashCommand.MODEL not in available_commands(host.window)
    assert SlashCommand.UNDO not in available_commands(host.window)
    intent = parse_slash(composer.value)
    host.look.look = "classic"
    dispatch_command(host, composer, intent)
    host.look.look = "terminal"
    composer.value = "/btw Different question"
    dispatch_command(host, composer, intent)
    composer.value = "/btw Explain the result."
    host.window._running = True
    dispatch_command(host, composer, intent)
    host.window._running = False
    host.window._plan_review_waiting = lambda: True
    dispatch_command(host, composer, intent)
    host.window._plan_review_waiting = lambda: False
    monkeypatch.setattr(staging, "_modal_open", lambda: True)
    dispatch_command(host, composer, intent)
    monkeypatch.setattr(staging, "_modal_open", lambda: False)
    host.model.open_request(RecordKind.APPROVAL, "Waiting")
    dispatch_command(host, composer, intent)
    assert not staged and composer.GetSelection() == (2, 5)


def test_existing_task_and_hosted_owner_open_dialog_with_starter_only(monkeypatch):
    from quill.ui import agent_window_replies, dialog_contract, hosted_ai_aside
    from quill.ui.hosted_ai_chat_more import ChatMoreMixin

    host, _, _, _ = _task()
    shown, captured = [], []
    window = host.window
    window._hooks = SimpleNamespace(announce=lambda _: None, submit=None)
    dialog = SimpleNamespace(_cancel_pending=lambda: None, Destroy=lambda: None)
    monkeypatch.setattr(
        agent_window_replies,
        "TaskAsideDialog",
        lambda *args, **kwargs: captured.append(kwargs) or dialog,
    )
    monkeypatch.setattr(dialog_contract, "show_modal_dialog", lambda *args: shown.append(args))

    def ready():
        return True

    agent_window_replies.AgentRepliesMixin.ask_aside(
        window, starter="Editable question", review_current=ready
    )
    assert len(shown) == 1 and captured[0]["starter"] == "Editable question"
    assert captured[0]["review_current"] is ready

    host, _, _, _ = _chat()
    window = host.window
    window._announce = lambda _: None
    window._ceiling = lambda: 1000
    window._direct = lambda: False
    captured.clear()
    monkeypatch.setattr(
        hosted_ai_aside, "ask_aside", lambda *args, **kwargs: captured.append((args, kwargs))
    )
    ChatMoreMixin._ask_aside(window, starter="Editable chat question", review_current=ready)
    assert captured[0][0][2] is window._conversation
    assert captured[0][1]["starter"] == "Editable chat question"
    assert captured[0][1]["review_current"] is ready


def test_actual_aside_ask_stale_and_late_answer_never_dispatched_or_kept(monkeypatch):
    from quill.ui.agent_window_replies import TaskAsideDialog
    from quill.ui.hosted_ai_aside import AsideDialog

    said = []
    holder = {}
    dialog = SimpleNamespace(
        busy=False,
        _review_current=lambda: False,
        _say_in_answer=said.append,
        _announce=said.append,
        question=SimpleNamespace(GetValue=lambda: pytest.fail("Stale question read or sent")),
        _task_runner=lambda: pytest.fail("Stale task runner accessed"),
        _history=AsideHistory(),
        _pending=holder,
        answer=SimpleNamespace(SetValue=lambda _: pytest.fail("Late raw answer displayed")),
    )
    for name in ("_review_is_current", "_review_changed", "_discard_stale_answer", "_mine"):
        setattr(dialog, name, MethodType(getattr(AsideDialog, name), dialog))
    monkeypatch.setattr(wx, "GetApp", lambda: None)
    AsideDialog.ask(dialog)
    TaskAsideDialog.ask(dialog)
    assert len(said) == 2 and all("Nothing was sent" in value for value in said)
    AsideDialog._answered(dialog, holder, "Ask", "Private late answer")
    assert dialog._pending is None and not dialog._history.asides
    assert "Nothing was kept" in said[-1] and "Private late answer" not in " ".join(said)


def test_existing_explicit_chat_ask_is_the_only_submission_path(monkeypatch):
    from quill.ui.hosted_ai_aside import AsideDialog

    host, composer, staged, _ = _chat()
    monkeypatch.setattr(staging, "_modal_open", lambda: False)
    dispatch_command(host, composer, parse_slash(composer.GetValue()))
    before = tuple(host.window._conversation.turns)
    calls = []
    service = SimpleNamespace(
        unavailable_reason=lambda _: "",
        converse=lambda *args, **kwargs: calls.append((args, kwargs)) or object(),
    )
    dialog = SimpleNamespace(
        busy=False,
        _review_current=staged[0]["review_current"],
        _conversation=host.window._conversation,
        _service=service,
        _ceiling=10000,
        _pending=None,
        _history=AsideHistory(),
        _announce=lambda _: None,
        _say_in_answer=lambda _: pytest.fail("Unexpected refusal"),
        question=SimpleNamespace(GetValue=lambda: "Reviewed and edited side question"),
    )
    for name in ("_review_is_current", "_review_changed"):
        setattr(dialog, name, MethodType(getattr(AsideDialog, name), dialog))
    monkeypatch.setattr(wx, "GetApp", lambda: None)
    assert not calls and dialog._pending is None
    AsideDialog.ask(dialog)
    assert len(calls) == 1 and dialog._pending is not None
    assert "Reviewed and edited side question" in calls[0][0][0]
    assert calls[0][1]["requires"] == ("text",) and calls[0][1]["notify"] is False
    assert tuple(host.window._conversation.turns) == before
    assert composer.GetValue() == "/btw Explain the chat." and not dialog._history.asides


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"),
    reason="native wx test needs display",
)
def test_native_aside_question_starter_is_editable_and_never_auto_sends(wx_session_app):
    from quill.ui.agent_window_replies import TaskAsideDialog
    from quill.ui.hosted_ai_aside import AsideDialog

    owner = wx.Frame(None, title="Original conversation")
    composer = wx.TextCtrl(owner, value="/btw Staged question")
    composer.SetSelection(1, 5)
    selection = composer.GetSelection()
    said = []
    service = SimpleNamespace(converse=lambda *_a, **_k: pytest.fail("Unexpected provider call"))
    for dialog in (
        AsideDialog(
            owner,
            service,
            Conversation(),
            AsideHistory(),
            said.append,
            ceiling=1000,
            starter="Staged question",
            review_current=lambda: False,
        ),
        TaskAsideDialog(
            owner,
            runner=lambda: pytest.fail("Unexpected runner access"),
            transcript=lambda: "",
            history=AsideHistory(),
            announce=said.append,
            starter="Staged question",
            review_current=lambda: False,
        ),
    ):
        try:
            assert dialog.question.GetValue() == "Staged question"
            assert dialog.question.IsEditable() and not dialog.busy
            dialog.question.SetValue("Edited side question")
            dialog.ask()
            assert "Nothing was sent" in dialog.answer.GetValue()
            assert (
                composer.GetValue() == "/btw Staged question"
                and composer.GetSelection() == selection
            )
            assert not dialog._history.asides
        finally:
            dialog.Destroy()
    owner.Destroy()
    wx.Yield()
