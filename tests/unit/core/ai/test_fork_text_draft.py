"""Fresh model and exact named text-only destination, no implicit provider send."""

from threading import Event

from quill.core.ai.conversation_model import ConversationModel, RecordKind

from quill.core.ai.agent_fork import prepare_fork
from quill.core.ai.connection_choice import ConnectionFacts
from quill.core.ai.fork_text_draft import (
    ForkTextService,
    fork_draft_text,
    new_fork_conversation,
    ready_fork_connections,
)


class Service:
    def __init__(self):
        self.calls = []
        self.cancelled = []
        self.model = "configured-model"
        self.provider = "OpenAI"
        self.facts = ConnectionFacts(
            stored="auto",
            free_connected=True,
            chatgpt_signed_in=True,
            own_key_ready=True,
            copilot_available=True,
            copilot_signed_in=True,
        )

    def release_facts(self):
        pass

    def connection_facts(self):
        return self.facts

    def can_do(self, feature, connection):
        return feature == "text"

    def route_names(self, connection):
        return (
            (f"your own {self.provider} key", self.provider)
            if connection == "own_key"
            else ("your GitHub Copilot", "GitHub")
        )

    def connection_model(self, connection):
        return self.model

    def converse(self, prompt, chunks, history, **kwargs):
        request = Event()
        self.calls.append((prompt, chunks, history, kwargs, request))
        return request

    def cancel(self, request):
        self.cancelled.append(request)
        request.set()


def test_only_real_text_only_connections_and_clean_fresh_draft_no_send():
    source = ConversationModel()
    source.start_turn("Question")
    source.append(RecordKind.ANSWER, "Answer")
    source.finish("completed")
    preview = prepare_fork(source, 1)
    before = source.turns
    service = Service()
    choices = ready_fork_connections(service)
    assert tuple(choice.connection for choice in choices) == ("own_key", "copilot")
    draft = fork_draft_text(preview)
    conversation = new_fork_conversation(choices[0])
    assert "Question" in draft and "Answer" in draft and "My new request:" in draft
    assert conversation.is_empty and conversation.excerpts == []
    assert conversation.model.session.id != source.session.id
    assert conversation.model.session.engine == choices[0].name
    assert source.turns == before and not service.calls


def test_explicit_send_pins_provider_without_context_tools_or_retry():
    service = Service()
    choice = ready_fork_connections(service)[1]
    fork = ForkTextService(service, choice, lambda: True)
    delivered, failures = [], []
    request = fork.converse(
        "Reviewed draft",
        [],
        [],
        on_done=lambda *args: delivered.append(args),
        on_error=failures.append,
    )
    assert len(service.calls) == 1
    prompt, chunks, history, options, actual = service.calls[0]
    assert request is actual
    assert (prompt, chunks, history) == ("Reviewed draft", None, [])
    assert options["connection"] == "copilot"
    assert options["requires"] == ("text",) and options["notify"] is False
    options["on_error"]("Failed")
    assert failures == ["Failed"] and not delivered
    assert len(service.calls) == 1  # no alternate provider, retry or Auto route
    assert not hasattr(fork, "agent_harness") and not hasattr(fork, "ask")


def test_revoked_permission_changed_provider_or_model_and_attachments_refuse():
    service = Service()
    choice = ready_fork_connections(service)[0]
    allowed = [True]
    fork = ForkTextService(service, choice, lambda: allowed[0])
    errors = []

    def send(chunks=None, requires=("text",)):
        return fork.converse(
            "text",
            chunks,
            [],
            requires=requires,
            on_done=lambda *_args: None,
            on_error=errors.append,
        )

    assert send(["hidden"]).is_set()
    assert send(requires=("text", "agent_tools")).is_set()
    allowed[0] = False
    assert send().is_set()
    allowed[0] = True
    service.provider = "Gemini"
    assert send().is_set()
    service.provider = "OpenAI"
    service.model = "other-model"
    assert send().is_set()
    assert len(errors) == 5 and not service.calls


def test_cancel_owner_discards_late_reply_and_cancels_only_own_request():
    service = Service()
    choice = ready_fork_connections(service)[0]
    fork = ForkTextService(service, choice, lambda: True)
    done = []
    event = fork.converse(
        "text", [], [], on_done=lambda *args: done.append(args), on_error=done.append
    )
    fork.cancel_pending()
    assert service.cancelled == [event] and event.is_set()
    service.calls[0][3]["on_done"]("late", None, 0)
    assert not done
