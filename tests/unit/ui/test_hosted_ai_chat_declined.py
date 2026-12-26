"""Ask says Declined: a refusal is its own row, said once, never sent again (#2612).

The AI Conversation window (Ask) is one implementation QUILL and QUILL Lite
share, so these hold for both. The service is a fake that answers when told.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

pytest.importorskip("wx")

from quill.core.ai import failure_record, sessions  # noqa: E402
from quill.core.ai.gateway_client import GatewayLimits  # noqa: E402
from quill.core.ai.task_failures import DECLINED_REMEDY  # noqa: E402
from tests.wx_session import shared_wx_app  # noqa: E402

REFUSAL = "I'm sorry, but I can't help with that."
POLICY = (
    "Google Gemini declined the request under its content policy. "
    "Error code QUILL-AI-OWN-KEY-FAILED."
)


@pytest.fixture(scope="module")
def wx_app():
    yield shared_wx_app()


class _Service:
    own_key_active = False
    limits = GatewayLimits(max_input_tokens=3000)

    def __init__(self) -> None:
        self.pending: list[tuple[str, Any, Any]] = []

    def unavailable_reason(self, _feature: str = "") -> str:
        return ""

    def converse(self, prompt, chunks, history, *, on_done, on_error, **_kw) -> None:  # noqa: ANN001
        self.pending.append((prompt, on_done, on_error))

    def answer(self, text: str) -> None:
        _prompt, on_done, _on_error = self.pending.pop(0)
        on_done(text, SimpleNamespace(monthly_cap=90, daily_cap=19), 0)

    def fail(self, said: str) -> None:
        _prompt, _on_done, on_error = self.pending.pop(0)
        on_error(said)


def _open(store, said: list[str]) -> tuple[Any, _Service]:
    from quill.ui.hosted_ai_chat import AiChatFrame

    service = _Service()
    return AiChatFrame(None, service, announce=said.append, store=store), service


def _send(frame: Any, text: str) -> None:
    frame._message.SetValue(text)
    frame._send()


def test_a_refusing_reply_is_a_declined_row_said_once(wx_app, tmp_path, quill_data_dir) -> None:
    said: list[str] = []
    frame, service = _open(tmp_path, said)
    try:
        _send(frame, "Write the scene")
        said.clear()
        service.answer(REFUSAL)

        assert frame._transcript.GetValue() == f"You: Write the scene\n\nAI, declined: {REFUSAL}"
        assert frame._status.GetValue() == "Declined."
        assert said == [f"Declined. {REFUSAL} {DECLINED_REMEDY}"]  # one announcement
        assert service.pending == []  # never sent again
        assert frame._send_button.IsEnabled()
        assert frame._message.GetValue() == ""
        assert failure_record.load()[0]["status"] == "declined"
    finally:
        frame.Destroy()


def test_an_empty_reply_is_declined_and_saved_in_words(wx_app, tmp_path, quill_data_dir) -> None:
    said: list[str] = []
    frame, service = _open(tmp_path, said)
    try:
        _send(frame, "Write the scene")
        service.answer("   ")
        assert "AI, declined: The AI sent back no answer, so it declined the request." in (
            frame._transcript.GetValue()
        )
        assert said[-1].startswith("Declined. The AI sent back no answer")
    finally:
        frame.Destroy()


def test_a_policy_failure_is_a_decline_not_a_problem(wx_app, tmp_path, quill_data_dir) -> None:
    said: list[str] = []
    frame, service = _open(tmp_path, said)
    try:
        _send(frame, "Write the scene")
        said.clear()
        service.fail(POLICY)

        transcript = frame._transcript.GetValue()
        assert transcript.endswith(
            "AI, declined: Google Gemini declined the request under its content policy."
        )
        assert "Error code" not in transcript  # the code is in the bundle, not the row
        assert said == [
            "Declined. Google Gemini declined the request under its content policy. "
            + DECLINED_REMEDY
        ]
        assert service.pending == []
        [entry] = failure_record.load()
        assert entry["status"] == "declined" and "QUILL-AI-OWN-KEY-FAILED" in entry["detail"]
    finally:
        frame.Destroy()


def test_an_ordinary_failure_is_still_a_problem(wx_app, tmp_path, quill_data_dir) -> None:
    said: list[str] = []
    frame, service = _open(tmp_path, said)
    try:
        _send(frame, "Write the scene")
        service.fail("The AI service is not answering right now.")
        assert "declined" not in frame._transcript.GetValue()
        assert frame._conversation.turns == []
        assert failure_record.load()[0]["status"] == "error"
    finally:
        frame.Destroy()


def test_an_answer_is_not_declined(wx_app, tmp_path, quill_data_dir) -> None:
    said: list[str] = []
    frame, service = _open(tmp_path, said)
    try:
        _send(frame, "Is my usage policy clear?")
        service.answer("Your usage policy section reads clearly.")
        assert "AI: Your usage policy section reads clearly." in frame._transcript.GetValue()
        assert "declined" not in frame._transcript.GetValue()
    finally:
        frame.Destroy()


def test_a_saved_decline_is_marked_when_opened_again(wx_app, tmp_path, quill_data_dir) -> None:
    said: list[str] = []
    frame, service = _open(tmp_path, said)
    try:
        _send(frame, "Write the scene")
        service.fail(POLICY)
        [summary] = sessions.list_sessions(directory=tmp_path)
        frame._start_over()
        frame.load_session(sessions.load_session(summary.session_id, directory=tmp_path))
        assert "AI, declined: Google Gemini declined" in frame._transcript.GetValue()
        assert frame._pairs()[-1][0] == "AI, declined"
    finally:
        frame.Destroy()
