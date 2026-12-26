"""Choose Your AI in the shared service (codex.md 10A): the stored choice, no
fall-through, the sentences of 10A.5, and GATE-CAPS on every request.

Real :class:`AiService`, real settings object, real capability registry; only
the network edge (the worker submit and ``wx.CallAfter``) and the credential
store are replaced.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.ai import own_key
from quill.core.ai.chatgpt_errors import (
    ChatGptBusyError,
    ChatGptLimitError,
    ChatGptSignedOutError,
    ChatGptUsageUnavailableError,
)
from quill.core.ai.connection_caps import CAPABILITIES, Claim, ConnectionRecord
from quill.ui import hosted_ai_connection_route as route_module
from quill.ui import hosted_ai_service_requests as request_module
from quill.ui.hosted_ai_service import AiService


class _Account:
    def __init__(self, *, signed_in: bool = False, ended: bool = False) -> None:
        self.signed_in = signed_in
        self.ended_by_openai = ended
        self.model = "gpt-6"
        self.web_search = False
        self.slug = "quill"
        self.marked = 0

    def mark_ended_by_openai(self) -> None:
        self.marked += 1
        self.signed_in = False
        self.ended_by_openai = True


class _App:
    ai_agent_name = "QUILL"

    def __init__(self, data_dir: Path, connection: str = "") -> None:
        self.data_dir = data_dir
        self.settings = SimpleNamespace(
            ai_connection=connection,
            ai_own_key_model="",
            ai_own_key_provider="openai",
            ai_copilot_model="",
            ai_codex_model="",
        )
        self.saves = 0

    def save_settings(self) -> None:
        self.saves += 1


@pytest.fixture
def world(tmp_path, monkeypatch):
    submitted: list[tuple[str, Any, Any, Any]] = []
    key = {"saved": False}
    monkeypatch.setattr(own_key, "has_own_key", lambda *_a: key["saved"])
    monkeypatch.setattr(
        request_module,
        "_submit",
        lambda name, func, *, on_success, on_failure: submitted.append((
            name,
            func,
            on_success,
            on_failure,
        )),
    )
    monkeypatch.setattr(request_module, "_call_after", lambda func, *args: func(*args))

    def make(connection: str = "", *, account: _Account | None = None) -> AiService:
        service = AiService(_App(tmp_path, connection))
        service._chatgpt = account or _Account()
        service.confirm_route_change = lambda _q: True
        return service

    return SimpleNamespace(make=make, submitted=submitted, key=key)


def _ask(service: AiService, **kwargs: Any) -> list[str]:
    told: list[str] = []
    service.ask("rewrite", "text", None, on_done=lambda *_a: None, on_error=told.append, **kwargs)
    return told


# -- the stored choice -------------------------------------------------------------- #


def test_the_first_read_migrates_once_and_saves(world) -> None:
    world.key["saved"] = True
    service = world.make("", account=_Account(signed_in=True))
    assert service.connection == "chatgpt"
    assert service._app.settings.ai_connection == "chatgpt"
    assert service._app.saves == 1
    service._chatgpt.signed_in = False  # the stored choice now stands on its own
    assert service.connection == "chatgpt" and service._app.saves == 1


def test_a_stored_choice_beats_the_old_precedence(world) -> None:
    world.key["saved"] = True
    service = world.make("own_key", account=_Account(signed_in=True))
    assert service.route == "own_key"
    assert service.own_key_active and not service.chatgpt_active


def test_signing_out_of_the_row_in_use_never_falls_through(world) -> None:
    service = world.make("own_key")  # no key saved any more
    assert _ask(service) == ["No AI is in use. Choose one."]
    assert world.submitted == []


def test_a_revoked_plan_fails_with_the_sentence_and_sends_nothing(world) -> None:
    service = world.make("chatgpt", account=_Account(signed_in=False, ended=True))
    told = _ask(service)
    assert told == [
        "Your ChatGPT plan sign-in has ended. Nothing was sent. "
        "Press Ctrl+4 to sign in again or choose another."
    ]
    assert world.submitted == []
    rows = {row.connection: row.text for row in service.connection_rows()}
    assert rows["chatgpt"] == "My ChatGPT plan, signed out by OpenAI"


def test_copilot_and_codex_say_not_available_yet(world) -> None:
    assert _ask(world.make("copilot"))[0].startswith("My GitHub Copilot is not available yet.")
    signed = _Account(signed_in=True)
    assert _ask(world.make("codex", account=signed))[0].startswith("Codex is not available yet.")
    assert world.submitted == []


def test_codex_single_requests_ride_the_plan_once_available(world) -> None:
    service = world.make("codex", account=_Account(signed_in=True))
    assert service.route == "chatgpt" and service.chatgpt_active


def test_choose_needs_a_ready_connection_and_marks_the_choice(world) -> None:
    service = world.make("free")
    assert not service.choose("chatgpt")
    assert service._app.settings.ai_connection == "free"
    service._chatgpt.signed_in = True
    assert service.choose("chatgpt")
    assert service._app.settings.ai_connection == "chatgpt"
    assert service._route_in_use[0] == "chatgpt"


def test_signing_in_is_choosing_but_a_model_change_is_not(world) -> None:
    service = world.make("free")
    service.note_readiness()
    service._chatgpt.signed_in = True  # the window signed in
    service.connection_changed("chatgpt")
    assert service._app.settings.ai_connection == "chatgpt"
    # Back to free deliberately; a model change in the ChatGPT window keeps it.
    service.choose("free")
    service.note_readiness()
    service.connection_changed("chatgpt")
    assert service._app.settings.ai_connection == "free"


def test_saving_a_key_chooses_it(world) -> None:
    service = world.make("free")
    service.note_readiness()
    world.key["saved"] = True
    service.connection_changed("own_key")
    assert service.connection == "own_key"


# -- GATE-CAPS, behaviourally ------------------------------------------------------- #


def _lacking(*missing: str):
    def record_for(connection: str, **_kw: Any) -> ConnectionRecord:
        claims = {cap: Claim(cap not in missing, "test record") for cap in CAPABILITIES}
        return ConnectionRecord(connection, claims)

    return record_for


@pytest.mark.parametrize("connection", ["free", "chatgpt", "own_key"])
@pytest.mark.parametrize("capability", ["text", "pictures"])
def test_no_request_reaches_a_connection_lacking_the_capability(
    world, monkeypatch, connection, capability
) -> None:
    world.key["saved"] = True
    service = world.make(connection, account=_Account(signed_in=True))
    monkeypatch.setattr(route_module, "record_for", _lacking(capability))
    told: list[str] = []
    service.ask(
        "rewrite", "t", None, on_done=lambda *_a: None, on_error=told.append, requires=(capability,)
    )
    service.converse(
        "hi", None, [], on_done=lambda *_a: None, on_error=told.append, requires=(capability,)
    )
    service.describe_image(Path("x.png"), "q", on_done=lambda _t: None, on_error=told.append)
    assert world.submitted == []
    assert len(told) == 3 and all("Nothing was sent." in said for said in told)


def test_a_request_the_connection_can_do_goes_out(world, monkeypatch) -> None:
    service = world.make("chatgpt", account=_Account(signed_in=True))
    monkeypatch.setattr(route_module, "record_for", _lacking())
    assert _ask(service) == []
    assert [name for name, *_ in world.submitted] == ["quill-ai-ask"]


def test_the_free_ai_cannot_take_a_picture(world) -> None:
    told: list[str] = []
    world.make("free").describe_image(
        Path("x.png"), "q", on_done=lambda _t: None, on_error=told.append
    )
    assert told == ["Pictures need a connection that can see. Nothing was sent."]
    assert world.submitted == []


def test_the_offer_and_label_come_from_the_registry(world) -> None:
    service = world.make("free", account=_Account(signed_in=True))
    assert service.needs_label("pictures") == "(needs a connection that sees)"
    assert service.capability_offer("pictures").target == "chatgpt"
    assert service.needs_label("text") == ""


# -- failures on the plan (10A.5) ---------------------------------------------------- #


def test_a_401_marks_the_plan_signed_out_by_openai_and_is_not_retried(world) -> None:
    account = _Account(signed_in=True)
    service = world.make("chatgpt", account=account)
    told: list[str] = []
    service.ask("rewrite", "t", None, on_done=lambda *_a: None, on_error=told.append)
    world.submitted[-1][3]("quill-ai-ask", ChatGptSignedOutError("gone"))
    assert told == [
        "Your ChatGPT plan sign-in has ended. Nothing was sent. "
        "Press Ctrl+4 to sign in again or choose another."
    ]
    assert account.marked == 1 and len(world.submitted) == 1
    # The next request says the same without sending anything.
    assert _ask(service)[0].startswith("Your ChatGPT plan sign-in has ended.")
    assert len(world.submitted) == 1


@pytest.mark.parametrize(
    ("error", "limit"),
    [
        (ChatGptLimitError("used up"), True),
        (ChatGptUsageUnavailableError("unavailable"), True),
        (ChatGptBusyError("slow down"), False),
    ],
)
def test_a_plan_limit_is_said_once_and_never_switched(world, error, limit) -> None:
    service = world.make("chatgpt", account=_Account(signed_in=True))
    told: list[str] = []
    service.ask("rewrite", "t", None, on_done=lambda *_a: None, on_error=told.append)
    world.submitted[-1][3]("quill-ai-ask", error)
    sentence = (
        "Your ChatGPT plan's limit for QUILL is reached. Nothing was sent. "
        "Manage usage is in the Usage window."
    )
    assert (told == [sentence]) is limit
    assert len(told) == 1 and len(world.submitted) == 1
    assert service.connection == "chatgpt"


def test_answers_are_delivered_as_text(world) -> None:
    service = world.make("chatgpt", account=_Account(signed_in=True))
    got: list[str] = []
    service.ask("rewrite", "t", None, on_done=lambda text, _q: got.append(text), on_error=print)
    world.submitted[-1][2]("quill-ai-ask", ("```mermaid\ngraph TD\n```", None))
    assert got == ["```text\ngraph TD\n```"]


def test_which_ai_and_usage_read_the_live_state(world, tmp_path) -> None:
    from quill.core.ai.chatgpt_usage import record_request

    record_request(tmp_path, "quill", input_tokens=3, output_tokens=2)
    service = world.make("chatgpt", account=_Account(signed_in=True))
    assert service.which_ai() == (
        "My ChatGPT plan, gpt-6, for answers and tasks. "
        "1 request today from QUILL, counted on this computer."
    )
    assert service.status_cell() == "AI: ChatGPT plan"
    sentences = [row.sentence for row in service.usage_rows()]
    assert sentences[1].startswith("My ChatGPT plan: 1 request today from QUILL")


def test_auto_routes_by_capability_and_announces_the_recipient_before_work(world) -> None:
    from quill.core.ai.connection_caps import AGENT_TOOLS
    from quill.core.ai.connection_choice import ConnectionFacts

    service = world.make("auto", account=_Account(signed_in=True))
    service.connection_facts = lambda: ConnectionFacts(
        stored="auto",
        chatgpt_signed_in=True,
        own_key_ready=True,
        own_key_provider="gemini",
        copilot_available=True,
        copilot_signed_in=True,
        codex_available=True,
    )
    said: list[str] = []
    service.route_announce = said.append

    assert service.request_connection(("text",), lambda _message: None) == "chatgpt"
    assert said == ["Auto chose your ChatGPT subscription. Your request will go to OpenAI."]
    # The plan runs tasks itself now, so Auto keeps a task on it.
    assert service.request_connection((AGENT_TOOLS,), lambda _message: None) == "chatgpt"
    assert said[-1] == "Auto chose your ChatGPT subscription. Your request will go to OpenAI."

    service.connection_facts = lambda: ConnectionFacts(
        stored="auto",
        own_key_ready=True,
        own_key_provider="gemini",
        copilot_available=True,
        copilot_signed_in=True,
    )
    assert service.request_connection((AGENT_TOOLS,), lambda _message: None) == "copilot"
    assert said[-1].startswith("Auto chose your GitHub Copilot.")


def test_auto_retries_after_connectivity_failure_only_after_confirmation(world) -> None:
    from urllib.error import URLError

    from quill.core.ai.connection_choice import ConnectionFacts

    service = world.make("auto", account=_Account(signed_in=True))
    service.connection_facts = lambda: ConnectionFacts(
        stored="auto", chatgpt_signed_in=True, own_key_ready=True, own_key_provider="gemini"
    )
    service._app.settings.ai_own_key_provider = "gemini"
    said: list[str] = []
    questions: list[str] = []
    service.route_announce = said.append
    service.confirm_route_change = lambda question: questions.append(question) or True
    errors: list[str] = []
    service.ask("rewrite", "text", None, on_done=lambda *_args: None, on_error=errors.append)
    assert [job[0] for job in world.submitted] == ["quill-ai-ask"]

    world.submitted[0][3]("quill-ai-ask", URLError("offline"))

    assert len(questions) == 1
    assert "Retry the same request with your own Google Gemini key?" in questions[0]
    assert "will go to Google" in questions[0]
    assert "may count toward that provider's limits or billing" in questions[0]
    assert [job[0] for job in world.submitted] == ["quill-ai-ask", "quill-ai-ask-retry"]
    assert said[-1].startswith("Retrying with your own Google Gemini key.")
    assert errors == []


def test_auto_does_not_retry_non_connectivity_failures(world) -> None:
    from quill.core.ai.connection_choice import ConnectionFacts

    service = world.make("auto", account=_Account(signed_in=True))
    service.connection_facts = lambda: ConnectionFacts(
        stored="auto", chatgpt_signed_in=True, own_key_ready=True
    )
    service.confirm_route_change = lambda _question: pytest.fail("unexpected retry confirmation")
    errors: list[str] = []
    service.ask("rewrite", "text", None, on_done=lambda *_args: None, on_error=errors.append)
    world.submitted[0][3]("quill-ai-ask", ValueError("invalid input"))
    assert len(world.submitted) == 1
    assert errors == [
        "The AI service is not answering right now. Try again in a moment. Nothing was used."
    ]


# -- the Auto and agent rules, pinned (#2527, codex.md 10A.15, decision 15) ------- #


def test_a_codex_401_says_codex_and_is_not_retried(world) -> None:
    account = _Account(signed_in=True)
    service = world.make("codex", account=account)
    sentence = service._failure_sentence(ChatGptSignedOutError("gone"), "codex")
    assert sentence == (
        "Your Codex sign-in (ChatGPT plan) has ended. Nothing was sent. "
        "Press Ctrl+4 to sign in again or choose another."
    )
    assert account.marked == 1 and world.submitted == []


def test_an_agent_task_is_never_offered_a_retry_even_in_auto(world) -> None:
    from urllib.error import URLError

    from quill.core.ai.connection_caps import AGENT_TOOLS
    from quill.core.ai.connection_choice import ConnectionFacts

    service = world.make("auto", account=_Account(signed_in=True))
    service.connection_facts = lambda: ConnectionFacts(
        stored="auto",
        chatgpt_signed_in=True,
        copilot_available=True,
        copilot_signed_in=True,
        codex_available=True,
    )
    service.confirm_route_change = lambda _q: pytest.fail("an agent task was offered a retry")
    # A connectivity failure, with other connections ready, is never offered for a task.
    assert service.confirm_auto_retry(URLError("offline"), "copilot", (AGENT_TOOLS,)) == ""
    told: list[str] = []
    service.ask(
        "task", "t", None, on_done=lambda *_a: None, on_error=told.append, requires=(AGENT_TOOLS,)
    )
    assert len(world.submitted) == 1
    world.submitted[0][3]("quill-ai-ask", URLError("offline"))
    assert len(world.submitted) == 1 and len(told) == 1


def test_the_agent_task_path_has_no_retry_or_fallback(world) -> None:
    """No module a task runs through can reach the Auto retry or a fallback."""
    import ast
    import importlib
    import inspect

    banned = {"_auto_retry", "confirm_auto_retry", "plan_fallback", "plan_substitution"}
    modules = [
        "quill.ui.hosted_ai_task_commands",
        "quill.ui.agent_window",
        "quill.ui.app_agent_task",
        "quill.core.ai.app_task",
        "quill.core.ai.harness.codex",
        "quill.core.ai.harness.native",
        "quill.core.ai.harness.loop_session",
        "quill.core.ai.harness.ollama_tools",
    ]
    for name in modules:
        tree = ast.parse(inspect.getsource(importlib.import_module(name)))
        used = {
            node.attr if isinstance(node, ast.Attribute) else node.id
            for node in ast.walk(tree)
            if isinstance(node, (ast.Attribute, ast.Name))
        }
        assert not used & banned, (name, used & banned)


@pytest.mark.parametrize(
    "error",
    [
        pytest.param("free", id="free-ai-limit"),
        pytest.param("own_key", id="own-key-limit"),
    ],
)
def test_an_own_key_or_free_limit_never_offers_a_switch(world, error) -> None:
    from quill.core.ai.connection_choice import ConnectionFacts
    from quill.core.ai.gateway_errors import GatewayQuotaError
    from quill.core.ai.own_key import OwnKeyError

    failure: BaseException = (
        GatewayQuotaError("You have used today's free requests.", scope="day")
        if error == "free"
        else OwnKeyError("OpenAI says this key has reached its limit.")
    )
    service = world.make("auto", account=_Account(signed_in=True))
    service.connection_facts = lambda: ConnectionFacts(
        stored="auto", chatgpt_signed_in=True, own_key_ready=True, free_connected=True
    )
    service.confirm_route_change = lambda _q: pytest.fail("a limit offered a switch")
    assert service.confirm_auto_retry(failure, error, ("text",)) == ""
    told: list[str] = []
    service.ask("rewrite", "t", None, on_done=lambda *_a: None, on_error=told.append)
    world.submitted[0][3]("quill-ai-ask", failure)
    assert len(world.submitted) == 1 and len(told) == 1
