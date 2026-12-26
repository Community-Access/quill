"""Regression: locally answered app help uses the actual conversation model."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("wx")

from quill.core.ai.hosted_chat import Conversation  # noqa: E402
from quill.ui.agent_views_host import AgentViewsHost  # noqa: E402
from quill.ui.hosted_ai_app_ask import AppAskFrame  # noqa: E402


def test_local_app_answer_updates_shared_model_and_classic_without_rebuild():
    conversation = Conversation()
    rows = []
    host = AgentViewsHost(conversation.model, rows.append)
    app = SimpleNamespace(
        _conversation=conversation,
        _local_answer=lambda: "Local help.",
        _status=Mock(),
        _message=Mock(),
        _announce=Mock(),
    )
    try:
        AppAskFrame._answer_here(app, SimpleNamespace(label="What can I do here?"))
        assert conversation.model.messages() == [
            ("You", "What can I do here?"),
            ("AI", "Local help."),
        ]
        assert [row.classic_text for row in rows] == [
            "You: What can I do here?",
            "AI: Local help.",
        ]
        app._message.SetFocus.assert_called_once_with()
        app._status.SetValue.assert_called_once()
        app._announce.assert_called_once()
    finally:
        host.close()
