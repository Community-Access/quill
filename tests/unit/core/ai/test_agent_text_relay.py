"""Actual model and named text contract, fake transport only."""

from threading import Event

import pytest

from quill.core.ai.agent_text_relay import RelaySource, TextRelay
from quill.core.ai.connection_choice import ConnectionFacts
from quill.core.ai.conversation_model import ConversationModel, RecordKind, SessionState
from quill.core.ai.fork_text_draft import ready_fork_connections


class Service:
    def __init__(self):
        self.calls = []
        self.cancelled = []
        self.facts = ConnectionFacts(
            stored="auto",
            free_connected=True,
            chatgpt_signed_in=True,
            own_key_ready=True,
            copilot_available=True,
            copilot_signed_in=True,
        )
        self.model = "chosen-model"

    def release_facts(self):
        pass

    def connection_facts(self):
        return self.facts

    def can_do(self, capability, _connection):
        return capability == "text"

    def route_names(self, route):
        return ("Own key", "Provider A") if route == "own_key" else ("Copilot", "GitHub")

    def connection_model(self, _connection):
        return self.model

    def converse(self, prompt, chunks, history, **kwargs):
        handle = Event()
        self.calls.append((prompt, chunks, history, kwargs, handle))
        return handle

    def cancel(self, event):
        self.cancelled.append(event)
        event.set()
        return True


def relay():
    service = Service()
    model = ConversationModel()
    model.start_turn("private earlier question not sent")
    model.append(RecordKind.ANSWER, "Earlier reply not sent")
    model.start_turn("separate current instruction not sent")
    answer = model.append(RecordKind.ANSWER, "Selected answer", speaker="Own key")
    model.finish("completed")
    source = RelaySource.capture(model, answer.id)
    choices = ready_fork_connections(service)
    allowed = [True]
    return (
        TextRelay(service, model, source, *choices, allowed=lambda: allowed[0]),
        service,
        model,
        allowed,
    )


def test_two_explicit_sends_and_no_automatic_forwarding_or_hidden_history():
    exchange, service, _model, _allowed = relay()
    assert not service.calls and exchange.used == 0
    draft = exchange.draft
    assert draft.recipient.connection == "copilot"
    assert "Selected answer" in draft.text
    assert "private earlier" not in draft.text and "current instruction" not in draft.text
    assert exchange.send(draft, draft.text)
    sent, chunks, history, args, _handle = service.calls[0]
    assert sent == draft.text and chunks is None and history == []
    assert args["requires"] == ("text",) and args["notify"] is False
    assert args["connection"] == "copilot"
    assert not exchange.send(draft, draft.text)
    args["on_done"]("Reviewer disagrees", None, 0)
    assert len(service.calls) == 1 and exchange.used == 1
    next_draft = exchange.draft
    assert next_draft.recipient.connection == "own_key"
    assert "Reviewer disagrees" in next_draft.text
    assert exchange.send(next_draft, next_draft.text)
    second = service.calls[1][3]
    assert second["connection"] == "own_key"
    second["on_done"]("Proposer replies", None, 0)
    assert exchange.draft is None and exchange.used == 2
    assert not exchange.send(next_draft, next_draft.text)
    assert [r.speaker for r in exchange.model.records if r.kind is RecordKind.ANSWER] == [
        "Own key",
        "Copilot",
        "Own key",
    ]


def test_revoke_and_changed_route_do_not_send():
    exchange, service, _model, allowed = relay()
    draft = exchange.draft
    allowed[0] = False
    assert not exchange.send(draft, draft.text) and not service.calls
    exchange, service, _model, _allowed = relay()
    draft = exchange.draft
    service.model = "new-model"
    assert not exchange.send(draft, draft.text) and not service.calls


def test_stale_source_or_pending_owner_refuses_and_ignores_late_reply():
    exchange, service, model, _allowed = relay()
    draft = exchange.draft
    model.start_turn("changed")
    assert not exchange.send(draft, draft.text) and not service.calls
    exchange, service, _model, allowed = relay()
    draft = exchange.draft
    assert exchange.send(draft, draft.text)
    allowed[0] = False
    service.calls[0][3]["on_done"]("Unwanted late reply", None, 0)
    assert exchange.draft is None and "Unwanted late reply" not in repr(exchange.model.records)


def test_stop_cancels_exact_request_and_no_fallback_on_error():
    exchange, service, _model, _allowed = relay()
    draft = exchange.draft
    assert exchange.send(draft, draft.text)
    handle = service.calls[0][4]
    exchange.stop()
    assert service.cancelled == [handle] and handle.is_set()
    service.calls[0][3]["on_done"]("Late", None, 0)
    assert exchange.draft is None and "Late" not in repr(exchange.model.records)
    exchange, service, _model, _allowed = relay()
    draft = exchange.draft
    assert exchange.send(draft, draft.text)
    service.calls[0][3]["on_error"]("private raw error")
    assert len(service.calls) == 1 and exchange.draft is None
    assert "private raw error" not in exchange.status


def test_oversize_or_recognized_secret_is_not_sent():
    exchange, service, _model, _allowed = relay()
    draft = exchange.draft
    assert not exchange.send(draft, "a" * 6001)
    assert not exchange.send(draft, "API key: sk-" + "a" * 40)
    assert not service.calls and exchange.draft is draft


def test_same_connection_or_unsettled_source_refuses():
    exchange, service, model, _allowed = relay()
    source = exchange._source
    choice = ready_fork_connections(service)[0]
    with pytest.raises(ValueError, match="distinct"):
        TextRelay(service, model, source, choice, choice, allowed=lambda: True)
    model.start_turn("working")
    model.set_state(SessionState.WORKING)
    with pytest.raises(ValueError):
        RelaySource.capture(model, source.record_id)


def test_provider_decline_ends_without_forwarding_and_reply_secret_is_masked():
    from quill.core.ai.provider_refusals import declined_by

    exchange, service, _model, _allowed = relay()
    draft = exchange.draft
    assert exchange.send(draft, draft.text)
    service.calls[0][3]["on_done"](declined_by("Copilot"), None, 0)
    assert exchange.draft is None and len(service.calls) == 1
    exchange, service, _model, _allowed = relay()
    draft = exchange.draft
    assert exchange.send(draft, draft.text)
    secret = "sk-" + "a" * 40
    service.calls[0][3]["on_done"]("Review API key: " + secret, None, 0)
    assert secret not in repr(exchange.model.records)
    assert exchange.draft is not None and secret not in exchange.draft.text
    assert len(service.calls) == 1
