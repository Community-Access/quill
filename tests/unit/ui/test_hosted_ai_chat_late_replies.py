"""A reply only ever joins the conversation it answers (#4705 rows 2 and 14).

The AI Conversation window is one implementation both editors open, so these
hold for QUILL and QUILL Lite alike. The service here answers when the test
says so, which is the whole point: everything interesting happens between a
message being sent and its reply arriving.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

pytest.importorskip("wx")

from quill.core.ai import sessions  # noqa: E402
from quill.core.ai.gateway_client import GatewayLimits  # noqa: E402
from quill.ui.hosted_ai_chat_replies import LATE_NOT_KEPT, LATE_SAME, LATE_SAVED  # noqa: E402
from tests.wx_session import shared_wx_app  # noqa: E402


@pytest.fixture(scope="module")
def wx_app():
    yield shared_wx_app()


class _SlowService:
    """Holds every reply until the test delivers it."""

    own_key_active = False
    limits = GatewayLimits(max_input_tokens=3000)

    def __init__(self) -> None:
        self.pending: list[tuple[str, Any, Any]] = []

    def unavailable_reason(self, _feature: str = "") -> str:
        return ""

    def converse(self, prompt, chunks, history, *, on_done, on_error, **_kw) -> None:  # noqa: ANN001
        self.pending.append((prompt, on_done, on_error))

    def answer(self, index: int = 0) -> None:
        prompt, on_done, _on_error = self.pending[index]
        on_done(f"Reply to {prompt}", SimpleNamespace(monthly_cap=90, daily_cap=19), 0)

    def fail(self, index: int = 0) -> None:
        _prompt, _on_done, on_error = self.pending[index]
        on_error("The AI service is not answering right now.")


def _chat(store, said: list[str]) -> tuple[Any, _SlowService]:
    from quill.ui.hosted_ai_chat import AiChatFrame

    service = _SlowService()
    return AiChatFrame(None, service, announce=said.append, store=store), service


def _send(frame: Any, text: str) -> None:
    frame._message.SetValue(text)
    frame._send()


def _saved_texts(store) -> list[list[str]]:
    out = []
    for summary in sessions.list_sessions(directory=store):
        session = sessions.load_session(summary.session_id, directory=store)
        out.append([turn.text for turn in sessions.current_path(session)])
    return sorted(out)


# --------------------------------------------------------------------------- #
# Row 2: a new or loaded conversation never receives an earlier reply
# --------------------------------------------------------------------------- #


def test_new_conversation_does_not_receive_the_earlier_reply(wx_app, tmp_path) -> None:
    said: list[str] = []
    frame, service = _chat(tmp_path, said)
    try:
        _send(frame, "About owls?")
        frame._start_over()

        service.answer()

        assert frame._transcript.GetValue() == ""
        assert frame._conversation.turns == []
        assert frame._session is None  # the new conversation has no saved file yet
        assert said[-1] == LATE_SAVED
        assert not any("Reply to About owls?" in line for line in said)
        # It was saved with the conversation it answers.
        assert _saved_texts(tmp_path) == [["About owls?", "Reply to About owls?"]]
    finally:
        frame.Destroy()


def test_new_conversation_can_send_at_once_and_keeps_its_own_reply(wx_app, tmp_path) -> None:
    said: list[str] = []
    frame, service = _chat(tmp_path, said)
    try:
        _send(frame, "About owls?")
        frame._start_over()
        assert frame._send_button.IsEnabled()
        _send(frame, "About bats?")

        service.answer(1)  # the new conversation's reply arrives first
        service.answer(0)  # and the earlier one after it

        transcript = frame._transcript.GetValue()
        assert "Reply to About bats?" in transcript
        assert "owls" not in transcript
        assert _saved_texts(tmp_path) == [
            ["About bats?", "Reply to About bats?"],
            ["About owls?", "Reply to About owls?"],
        ]
    finally:
        frame.Destroy()


def test_a_loaded_conversation_does_not_receive_the_earlier_reply(wx_app, tmp_path) -> None:
    old = sessions.record_exchange(None, "Old question?", "Old answer.", directory=tmp_path)
    said: list[str] = []
    frame, service = _chat(tmp_path, said)
    try:
        _send(frame, "About owls?")
        frame.load_session(old)

        service.answer()

        assert "owls" not in frame._transcript.GetValue()
        assert said[-1] == LATE_SAVED
        assert _saved_texts(tmp_path) == [
            ["About owls?", "Reply to About owls?"],
            ["Old question?", "Old answer."],
        ]
    finally:
        frame.Destroy()


def test_the_same_saved_conversation_opened_again_takes_its_own_reply(wx_app, tmp_path) -> None:
    old = sessions.record_exchange(None, "Old question?", "Old answer.", directory=tmp_path)
    said: list[str] = []
    frame, service = _chat(tmp_path, said)
    try:
        frame.load_session(old)
        _send(frame, "And then?")
        frame.load_session(sessions.load_session(old.session_id, directory=tmp_path))

        service.answer()

        assert "Reply to And then?" in frame._transcript.GetValue()
        assert said[-1].startswith(LATE_SAME)
        _send(frame, "Once more?")
        service.answer(1)
        # One file, and the later save did not lose the late exchange.
        assert _saved_texts(tmp_path) == [
            [
                "Old question?",
                "Old answer.",
                "And then?",
                "Reply to And then?",
                "Once more?",
                "Reply to Once more?",
            ]
        ]
    finally:
        frame.Destroy()


def test_without_a_store_the_late_reply_is_said_to_be_gone(wx_app) -> None:
    said: list[str] = []
    frame, service = _chat(None, said)
    try:
        _send(frame, "About owls?")
        frame._start_over()

        service.answer()

        assert frame._transcript.GetValue() == ""
        assert said[-1] == LATE_NOT_KEPT
    finally:
        frame.Destroy()


def test_a_failure_in_a_conversation_that_was_left_is_not_reported_in_the_new_one(
    wx_app, tmp_path
) -> None:
    said: list[str] = []
    frame, service = _chat(tmp_path, said)
    try:
        _send(frame, "About owls?")
        frame._start_over()
        _send(frame, "About bats?")
        before = list(said)

        service.fail(0)

        assert said == before
        assert frame._busy  # the new conversation is still waiting for its own reply
        assert frame._status.GetValue() == "Working..."
    finally:
        frame.Destroy()


# --------------------------------------------------------------------------- #
# Row 14: closing the window while a reply is on its way
# --------------------------------------------------------------------------- #


def test_a_reply_after_close_is_spoken_and_saved(wx_app, tmp_path) -> None:
    said: list[str] = []
    frame, service = _chat(tmp_path, said)
    _send(frame, "About owls?")
    frame.Close()

    service.answer()

    assert said[-1] == "Reply to About owls?"
    # What was heard can be found again: it is not announced and then dropped.
    assert _saved_texts(tmp_path) == [["About owls?", "Reply to About owls?"]]


def test_a_reply_after_close_joins_the_conversation_that_was_open(wx_app, tmp_path) -> None:
    said: list[str] = []
    frame, service = _chat(tmp_path, said)
    _send(frame, "First?")
    service.answer(0)
    _send(frame, "Second?")
    frame.Close()

    service.answer(1)

    assert _saved_texts(tmp_path) == [["First?", "Reply to First?", "Second?", "Reply to Second?"]]


def test_a_reply_left_behind_and_then_closed_on_is_saved_and_not_spoken(wx_app, tmp_path) -> None:
    said: list[str] = []
    frame, service = _chat(tmp_path, said)
    _send(frame, "About owls?")
    frame._start_over()
    frame.Close()
    before = list(said)

    service.answer()

    assert said == before
    assert _saved_texts(tmp_path) == [["About owls?", "Reply to About owls?"]]
