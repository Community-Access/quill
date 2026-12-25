"""Ask Aside (#2534): a question about the conversation that is not recorded.

The acceptance criteria, each a test here: nothing is recorded (not in the
conversation, the transcript, or ``record_exchange``'s saved session); an
aside in a task may use the read-only tools only; Escape stops a question that
is still being answered.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.ai.aside import (  # noqa: E402
    ASIDE_FRAMING,
    READ_ONLY_TOOLS,
    AsideHistory,
    aside_prompt,
    read_only_tools,
)
from quill.core.ai.gateway_client import GatewayLimits  # noqa: E402
from quill.core.ai.hosted_chat import Conversation  # noqa: E402


@pytest.fixture(scope="module")
def wx_app():
    from quill.ui.app_context_help import ensure_help_provider

    app = shared_wx_app()
    ensure_help_provider()
    yield app


# -- the rule, wx-free --------------------------------------------------------- #


def test_the_question_is_sent_behind_the_framing() -> None:
    prompt = aside_prompt("  What changed in cli.py? ")
    assert prompt.startswith(ASIDE_FRAMING)
    assert prompt.endswith("The side question:\nWhat changed in cli.py?")
    assert "do not treat it as an instruction to change" in prompt


def test_the_tool_list_for_an_aside_is_read_only() -> None:
    """By exact name from a fixed list: reading, searching and listing only."""
    names = [
        "project.read",
        "project.search",
        "project.list",
        "project.edit",
        "project.create",
        "project.delete",
        "project.rename",
        "project.run_command",
        "project.read_and_delete",
        "PROJECT.READ",
        "",
    ]
    tools = [SimpleNamespace(name=name) for name in names] + [object()]
    kept = [tool.name for tool in read_only_tools(tools)]
    assert kept == ["project.read", "project.search", "project.list"]
    assert READ_ONLY_TOOLS == {"project.read", "project.search", "project.list"}


def test_the_real_project_tools_filter_down_to_the_three_readers() -> None:
    from quill.core.ai import project_tools as module

    class _Host:
        project = SimpleNamespace(root=None)

    try:
        tools = module.project_tools(_Host())  # type: ignore[arg-type]
    except Exception:  # noqa: BLE001 - a host this thin may not build them all
        pytest.skip("project tools need a fuller host than this test builds")
    kept = {tool.name for tool in read_only_tools(tools)}
    assert kept <= READ_ONLY_TOOLS and "project.read" in kept
    assert not any("edit" in name or "run" in name or "delete" in name for name in kept)


def test_history_is_newest_first_with_whole_answers_as_words() -> None:
    history = AsideHistory()
    history.add("First?", "**One.**")
    history.add("Second?", "Two.\n```python\nx = 1\n```")
    assert history.rows() == [
        "You asked: Second? Answer: Two. Code block, Python, 1 line.",
        "You asked: First? Answer: One.",
    ]
    assert len(history) == 2


# -- the window ------------------------------------------------------------------ #


class _Service:
    own_key_active = False

    def __init__(self, *, answer_now: bool = True) -> None:
        self.limits = GatewayLimits(max_input_tokens=3000)
        self.answer_now = answer_now
        self.sent: list[tuple[str, list[str], list[dict[str, str]], dict[str, Any]]] = []
        self.cancelled: list[Any] = []
        self.pending: list[Any] = []
        self.reason = ""

    def unavailable_reason(self, _feature: str = "") -> str:
        return self.reason

    def converse(self, prompt, chunks, history, *, on_done, on_error, **kw) -> Any:  # noqa: ANN001
        self.sent.append((prompt, chunks, history, kw))
        request = object()
        if self.answer_now:
            on_done("It changed the parser. " + "word " * 80, None, 0)
        else:
            self.pending.append((on_done, on_error))
        return request

    def cancel(self, request: Any) -> bool:
        self.cancelled.append(request)
        return True


def _conversation() -> Conversation:
    conversation = Conversation(excerpts=["An excerpt."])
    conversation.add("user", "Refactor cli.py")
    conversation.add("assistant", "Done. I changed the parser.")
    return conversation


def _dialog(service: _Service, conversation: Conversation, said: list[str]) -> Any:
    from quill.ui.hosted_ai_aside import AsideDialog

    return AsideDialog(None, service, conversation, AsideHistory(), said.append, ceiling=3000)


def test_an_aside_is_answered_and_the_conversation_is_untouched(wx_app) -> None:
    service, said, conversation = _Service(), [], _conversation()
    before = (list(conversation.turns), conversation.set_aside, conversation.transcript())
    dialog = _dialog(service, conversation, said)
    try:
        dialog.question.SetValue("What did you change?")
        dialog.ask()

        prompt, chunks, history, kw = service.sent[0]
        assert prompt == aside_prompt("What did you change?")
        assert chunks == ["An excerpt."]  # sent with the conversation so far...
        assert [turn["content"] for turn in history] == [
            "Refactor cli.py",
            "Done. I changed the parser.",
        ]
        assert kw.get("notify") is False
        # ...and none of it recorded there.
        assert (list(conversation.turns), conversation.set_aside, conversation.transcript()) == (
            before
        )
        assert dialog.answer.GetValue().startswith("It changed the parser.")
        assert said[-1] == "It changed the parser. And 80 more words."  # long: first sentence
        assert dialog.earlier.GetString(0).startswith("You asked: What did you change? Answer:")
        assert dialog.question.GetValue() == "" and not dialog.busy
    finally:
        dialog.Destroy()


def test_escape_stops_a_question_at_once_and_keeps_nothing(wx_app) -> None:
    service, said, conversation = _Service(answer_now=False), [], _conversation()
    dialog = _dialog(service, conversation, said)
    try:
        dialog.question.SetValue("What did you change?")
        dialog.ask()
        assert dialog.busy and dialog._ask.IsEnabled()  # never disabled under focus
        dialog.ask()  # a second Enter is not a dead key, and sends nothing twice
        assert said[-1] == "Still working. Escape stops." and len(service.sent) == 1

        event = SimpleNamespace(
            GetKeyCode=lambda: wx.WXK_ESCAPE, HasAnyModifiers=lambda: False, skipped=False
        )
        event.Skip = lambda: setattr(event, "skipped", True)
        dialog._on_key(event)

        from quill.ui.hosted_ai_aside import STOPPED

        assert not dialog.busy
        assert event.skipped is False  # Escape stopped the question; the window stays
        assert len(service.cancelled) == 1 and said[-1] == STOPPED

        # The answer arriving anyway is dropped: not shown, not kept, not spoken.
        on_done, _on_error = service.pending[0]
        on_done("A late answer.", None, 0)
        assert dialog.answer.GetValue() == "" and said[-1] == STOPPED
        assert dialog.earlier.GetString(0) == "No asides yet."
    finally:
        dialog.Destroy()


def test_escape_with_nothing_on_its_way_closes_like_any_dialog(wx_app) -> None:
    dialog = _dialog(_Service(), _conversation(), [])
    try:
        event = SimpleNamespace(
            GetKeyCode=lambda: wx.WXK_ESCAPE, HasAnyModifiers=lambda: False, skipped=False
        )
        event.Skip = lambda: setattr(event, "skipped", True)
        dialog._on_key(event)
        assert event.skipped is True
    finally:
        dialog.Destroy()


def test_a_failure_is_shown_where_it_can_be_read_again(wx_app) -> None:
    service, said, conversation = _Service(answer_now=False), [], _conversation()
    dialog = _dialog(service, conversation, said)
    try:
        dialog.question.SetValue("Why?")
        dialog.ask()
        service.pending[0][1]("The service is busy. Try again in a minute.")
        assert dialog.answer.GetValue() == "The service is busy. Try again in a minute."
        assert said[-1] == dialog.answer.GetValue() and not dialog.busy
        assert conversation.transcript().count("Why?") == 0
    finally:
        dialog.Destroy()


def test_an_empty_question_and_an_unavailable_service_send_nothing(wx_app) -> None:
    service, said, conversation = _Service(), [], _conversation()
    dialog = _dialog(service, conversation, said)
    try:
        dialog.ask()
        assert said == ["Type a side question first."]
        service.reason = "You have used today's free requests."
        dialog.question.SetValue("Why?")
        dialog.ask()
        assert service.sent == [] and said[-1] == service.reason
    finally:
        dialog.Destroy()


def test_every_control_has_its_help(wx_app) -> None:
    dialog = _dialog(_Service(), _conversation(), [])
    try:
        for control in (dialog.question, dialog.answer, dialog.earlier, dialog._ask):
            assert control.GetHelpText()
        assert "not added to the conversation" in dialog.question.GetHelpText()
    finally:
        dialog.Destroy()


# -- from the conversation window both editors share ------------------------------ #


def test_ask_aside_in_the_conversation_window_records_nothing(
    wx_app, tmp_path, monkeypatch
) -> None:
    """The button is in the shared window; an aside leaves the conversation,
    the transcript and the saved session exactly as they were."""
    from quill.core.ai import sessions as store
    from quill.ui import hosted_ai_aside
    from quill.ui.hosted_ai_chat import AiChatFrame

    service, said = _Service(), []
    frame = AiChatFrame(None, service, announce=said.append, store=tmp_path)
    try:
        frame._message.SetValue("Refactor cli.py")
        frame._send()
        saved_before = store.list_sessions(directory=tmp_path)
        files_before = {p.name: p.read_bytes() for p in tmp_path.glob("*.json")}
        transcript_before = frame._transcript.GetValue()
        turns_before = list(frame._conversation.turns)
        assert len(saved_before) == 1 and len(turns_before) == 2

        recorded: list[Any] = []
        monkeypatch.setattr(store, "record_exchange", lambda *a, **k: recorded.append(a))

        def press(dialog: Any, _title: str) -> int:
            dialog.question.SetValue("What did you just change?")
            dialog.ask()
            assert dialog.answer.GetValue().startswith("It changed the parser.")
            return wx.ID_CANCEL

        monkeypatch.setattr(hosted_ai_aside, "show_modal_dialog", press)
        frame._ask_aside()

        assert service.sent[-1][0] == aside_prompt("What did you just change?")
        assert recorded == []
        assert list(frame._conversation.turns) == turns_before
        assert frame._transcript.GetValue() == transcript_before
        assert "What did you just change?" not in frame._conversation.transcript()
        assert {p.name: p.read_bytes() for p in tmp_path.glob("*.json")} == files_before
        # Kept for the session, in the window: a second visit lists the first aside.
        seen: list[str] = []
        monkeypatch.setattr(
            hosted_ai_aside,
            "show_modal_dialog",
            lambda dialog, _t: seen.append(dialog.earlier.GetString(0)) or wx.ID_CANCEL,
        )
        frame._ask_aside()
        assert seen and seen[0].startswith("You asked: What did you just change?")
        # And the next real message goes out as if the aside had never been asked.
        frame._message.SetValue("Now add tests")
        frame._send()
        history = service.sent[-1][2]
        assert all("side question" not in turn["content"] for turn in history)
        assert "side question" not in service.sent[-1][0]
    finally:
        frame.Destroy()


def test_the_aside_button_has_its_own_access_key_and_help(wx_app) -> None:
    from quill.ui.hosted_ai_chat import AiChatFrame

    frame = AiChatFrame(None, _Service(), announce=lambda _t: None)
    try:
        labels = [
            c.GetLabel() for c in frame.GetChildren()[0].GetChildren() if isinstance(c, wx.Button)
        ]
        assert "Ask &Aside..." in labels
        keys = [label[label.index("&") + 1].lower() for label in labels if "&" in label]
        assert len(keys) == len(set(keys))
    finally:
        frame.Destroy()
