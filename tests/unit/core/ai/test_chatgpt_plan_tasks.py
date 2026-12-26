"""Agent tasks on My ChatGPT plan through QUILL's own loop, for everyone.

Offline only: fake openers stand in for OpenAI's ``/models`` and streamed
``/responses``, scripted to ask for a function call, take the tool's output
and complete. Nothing signs in and nothing is sent.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.ai import chatgpt_http
from quill.core.ai import connection_caps as caps
from quill.core.ai.activity_log import ActivityLog
from quill.core.ai.app_task import AppTaskRunner, AppTaskSpec
from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.family_tools import FamilyTool, FamilyToolRegistry
from quill.core.ai.harness import AgentSpec, AIContext, supports_app_tools
from quill.core.ai.harness.chatgpt_tools import (
    FORBIDDEN_FIELDS,
    LOG_PREFIX,
    ChatGptToolHarness,
    request_body,
    responses_input,
    responses_tools,
)
from quill.core.ai.permissions import PermissionBroker, PermissionCategory, RiskLevel
from quill.core.ai.task_failures import explain, settle
from quill.core.ai.tool_gateway import AgentIdentity

_TOKEN = "tok-never-logged"
_PROMPT = "Count the lines of my shopping list"
_DOCUMENT = "Shopping list\nApples\nBread"
_LOGGER = "quill.core.ai.harness.chatgpt_tools"


@pytest.fixture(autouse=True)
def _no_model_overrides(monkeypatch: pytest.MonkeyPatch) -> None:
    # The hidden switch of the live check is gone; nothing in the environment matters.
    monkeypatch.delenv("QUILL_CHATGPT_TASKS_LIVE_CHECK", raising=False)
    caps.clear_model_capabilities()


# -- fakes ------------------------------------------------------------------------- #


class _Account:
    def __init__(self, model: str = "gpt-6") -> None:
        self.model = model
        self.slug = "quill"
        self.data_dir = None
        self.signed_in = True
        self.ended_by_openai = False
        self.tokens_asked = 0

    def access_token(self) -> str:
        self.tokens_asked += 1
        return _TOKEN

    def set_model(self, model: str) -> None:
        self.model = model


def _models_opener(*slugs: str):
    listed = [{"slug": s, "display_name": s.upper(), "visibility": "list"} for s in slugs]
    listed.append({"slug": "secret-model", "display_name": "Hidden", "visibility": "hidden"})

    def opener(_request: Any) -> tuple[int, bytes]:
        return 200, json.dumps({"models": listed}).encode("utf-8")

    return opener


def _sse(*events: dict[str, Any]) -> list[bytes]:
    lines: list[bytes] = []
    for event in events:
        lines += [f"event: {event['type']}".encode(), f"data: {json.dumps(event)}".encode(), b""]
    return lines


def _call(call_id: str, name: str, arguments: dict[str, Any]) -> list[bytes]:
    item = {
        "type": "function_call",
        "id": f"fc_{call_id}",
        "call_id": call_id,
        "name": name,
        "arguments": json.dumps(arguments),
        "status": "completed",
    }
    return _sse(
        {"type": "response.created", "response": {"id": "r1"}},
        {"type": "response.output_item.added", "item": {**item, "arguments": ""}},
        {"type": "response.output_item.done", "item": item},
        {
            "type": "response.completed",
            "response": {"output": [item], "usage": {"input_tokens": 50, "output_tokens": 9}},
        },
    )


def _answer(text: str) -> list[bytes]:
    return _sse(
        {"type": "response.output_text.delta", "delta": text},
        {
            "type": "response.completed",
            "response": {"output": [], "usage": {"input_tokens": 70, "output_tokens": 5}},
        },
    )


class _Script:
    """A stream opener answering each request with the next scripted reply."""

    def __init__(self, *replies: Any) -> None:
        self.replies = list(replies)
        self.bodies: list[dict[str, Any]] = []
        self.headers: list[dict[str, str]] = []
        self.urls: list[str] = []

    def __call__(self, request: Any):
        self.bodies.append(json.loads(request.data.decode("utf-8")))
        self.headers.append(dict(request.header_items()))
        self.urls.append(request.full_url)
        reply = self.replies.pop(0)
        if callable(reply):
            yield from reply()
        else:
            yield from reply


def _refused(status: int, code: str, param: str = ""):
    body = json.dumps({"error": {"code": code, "message": "", "param": param}}).encode("utf-8")

    def reply():
        raise chatgpt_http._http_failure(status, body, "https://api.openai.com/v1/responses", {})
        yield b""  # pragma: no cover - a generator, like the real opener

    return reply


class _Approver:
    def __init__(self, choice: ApprovalChoice) -> None:
        self.choice = choice
        self.asked: list[str] = []

    def ask(self, _tool: Any, summary: str) -> ApprovalChoice:
        self.asked.append(summary)
        return self.choice


def _app_tools(log: list[str]) -> list[FamilyTool]:
    return [
        FamilyTool(
            name="doc.read",
            description="Read the document.",
            handler=lambda _a: _DOCUMENT,
            app="doc",
            category=PermissionCategory.READ_WORKSPACE,
        ),
        FamilyTool(
            name="doc.mark",
            description="Mark the document as counted.",
            handler=lambda _a: log.append("marked") or "Marked.",
            app="doc",
            category=PermissionCategory.SCHEDULE,
            mutating=True,
            summarize=lambda _a: "Mark the shopping list as counted.",
        ),
    ]


_SPEC = AppTaskSpec(
    app="doc",
    agent_id="doc-task",
    title="Count",
    instructions="Help with the document.",
    done_words={"doc.mark": "Marked the document"},
    noun="change",
)


def _harness(script: _Script, account: _Account | None = None) -> ChatGptToolHarness:
    return ChatGptToolHarness(
        account or _Account(), opener=script, models_opener=_models_opener("gpt-6", "gpt-6-mini")
    )


def _registry() -> FamilyToolRegistry:
    registry = FamilyToolRegistry(
        PermissionBroker(),
        ActivityLog(),
        AgentIdentity("t", RiskLevel.MEDIUM, harness="chatgpt"),
        app_scope="doc",
    )
    registry.register_app("doc", _app_tools([]))
    return registry


def _session(script: _Script, approver: Any = None) -> Any:
    agent = AgentSpec(id="d", display_name="D", system_prompt="Be careful.")
    return _harness(script).start_tool_session(
        agent,
        AIContext(prompt=_PROMPT, context_text=_DOCUMENT),
        _registry(),
        approver or _Approver(ApprovalChoice.ONCE),
        lambda _e: None,
    )


def _log_lines(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.name == _LOGGER]


# -- on for everyone -------------------------------------------------------------- #


def test_no_switch_is_needed_and_the_switch_module_is_gone() -> None:
    import importlib.util

    assert importlib.util.find_spec("quill.core.ai.chatgpt_tasks_live") is None


def test_the_plan_claims_agent_tasks_with_a_documented_source() -> None:
    record = caps.record_for(caps.CHATGPT)
    assert caps.can(record, caps.AGENT_TOOLS)
    source = record.claim(caps.AGENT_TOOLS).source
    assert "developers.openai.com/siwc" in source and "chatgpt_tools.py" in source
    assert record.claim(caps.AGENT_TOOLS).note == ""
    # Auto picks the plan for a task when it is the one set up.
    assert (
        caps.auto_connection((caps.AGENT_TOOLS,), caps.all_records(), set_up=["chatgpt"])
        == caps.CHATGPT
    )


def test_the_plan_runs_tasks_through_quills_loop(tmp_path: Path) -> None:
    harness = _service(tmp_path).agent_harness(caps.CHATGPT)
    assert isinstance(harness, ChatGptToolHarness) and supports_app_tools(harness)
    assert harness.id == "chatgpt" and harness.account is not None


def test_the_ai_hub_lists_the_plans_task_engine() -> None:
    from quill.core.ai.engines import build_engine_registry
    from quill.core.ai.harness.chatgpt_tools import SINGLE_REQUEST_SENTENCE

    engine = build_engine_registry().get("chatgpt")
    assert engine is not None and engine.is_available() == (True, None)
    said: list[Any] = []
    result = engine.start_session(None, None, None, None, said.append).run()  # type: ignore[arg-type]
    assert result.status == "error" and result.error == SINGLE_REQUEST_SENTENCE


def test_the_switch_offer_for_tasks_names_the_plan() -> None:
    offer = caps.switch_offer(caps.AGENT_TOOLS, set_up=["free", "chatgpt"], in_use="free")
    assert offer.target == caps.CHATGPT and "My ChatGPT plan can" in offer.sentence


def _service(tmp_path: Path) -> Any:
    from quill.ui.hosted_ai_service import AiService

    app = SimpleNamespace(
        ai_agent_name="QUILL",
        data_dir=tmp_path,
        settings=SimpleNamespace(
            ai_connection=caps.CHATGPT,
            ai_own_key_model="",
            ai_own_key_provider="openai",
            ai_copilot_model="",
            ai_codex_model="",
        ),
        save_settings=lambda: None,
    )
    service = AiService(app)
    service._chatgpt = _Account()
    service.route_announce = lambda _s: None
    return service


# -- the request ------------------------------------------------------------------ #


def test_the_request_body_has_what_openai_requires_and_nothing_it_forbids(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger=_LOGGER)
    script = _Script(_call("call_1", "doc_read", {}), _answer("It has 3 lines."))
    result = _session(script).run()

    assert result.status == "completed" and result.final_text == "It has 3 lines."
    assert len(script.bodies) == 2
    for body in script.bodies:
        assert body["store"] is False and body["stream"] is True
        assert body["model"] == "gpt-6"
        assert not FORBIDDEN_FIELDS.intersection(body)
        assert set(body) == {"model", "input", "instructions", "tools", "store", "stream"}
        assert body["instructions"].startswith("Be careful.")
        assert all(item.get("role") != "system" for item in body["input"])
        assert all(tool["type"] == "function" for tool in body["tools"])
        assert {t["name"] for t in body["tools"]} == {"doc_read", "doc_mark"}
    assert script.urls == ["https://api.openai.com/v1/responses"] * 2
    assert script.headers[0]["Authorization"] == f"Bearer {_TOKEN}"
    # The whole history goes again: the first message, the call, and its output.
    second = script.bodies[1]["input"]
    assert second[0]["role"] == "user" and _PROMPT in second[0]["content"][0]["text"]
    assert second[1] == {
        "type": "function_call",
        "call_id": "call_1",
        "name": "doc_read",
        "arguments": "{}",
    }
    assert second[2] == {"type": "function_call_output", "call_id": "call_1", "output": _DOCUMENT}

    lines = _log_lines(caplog)
    assert lines == [
        f"{LOG_PREFIX} model gpt-6.",
        f"{LOG_PREFIX} function tools offered: doc_read, doc_mark.",
        f"{LOG_PREFIX} tool call doc_read, call id call_1.",
        f"{LOG_PREFIX} turn ended (completed); QUILL tool calls in this turn: 1.",
    ]
    text = "\n".join(lines)
    assert _TOKEN not in text and _PROMPT not in text and "Apples" not in text


def test_only_function_tools_are_ever_offered() -> None:
    tools = responses_tools([
        {"type": "function", "function": {"name": "doc_read", "parameters": {"type": "object"}}},
        {"type": "web_search"},
        {"type": "image_generation"},
        {"type": "file_search"},
    ])
    assert tools == [
        {
            "type": "function",
            "name": "doc_read",
            "description": "",
            "parameters": {"type": "object"},
            "strict": False,
        }
    ]


def test_system_text_becomes_instructions_and_never_an_item() -> None:
    instructions, items = responses_input([
        {"role": "system", "content": "Rules."},
        {"role": "user", "content": "Hi"},
        {"role": "assistant", "content": "Hello"},
    ])
    assert instructions == "Rules."
    assert items == [
        {"role": "user", "content": [{"type": "input_text", "text": "Hi"}]},
        {"role": "assistant", "content": [{"type": "output_text", "text": "Hello"}]},
    ]
    body = request_body("gpt-6", instructions, items, [])
    assert "tools" not in body and body["instructions"] == "Rules."


def test_a_model_the_account_does_not_list_sends_nothing() -> None:
    script = _Script()
    harness = ChatGptToolHarness(
        _Account(model="secret-model"), opener=script, models_opener=_models_opener("gpt-6")
    )
    session = harness.start_tool_session(
        AgentSpec(id="d", display_name="D", system_prompt=""),
        AIContext(prompt="x"),
        _registry(),
        _Approver(ApprovalChoice.ONCE),
        lambda _e: None,
    )
    result = session.run()
    assert result.status == "error" and "does not list the model secret-model" in result.error
    assert script.bodies == []


def test_no_saved_model_uses_the_plans_first_like_ask_does() -> None:
    account = _Account(model="")
    script = _Script(_answer("Hi."))
    harness = ChatGptToolHarness(
        account, opener=script, models_opener=_models_opener("gpt-6-mini", "gpt-6")
    )
    session = harness.start_tool_session(
        AgentSpec(id="d", display_name="D", system_prompt=""),
        AIContext(prompt="x"),
        _registry(),
        _Approver(ApprovalChoice.ONCE),
        lambda _e: None,
    )
    assert session.run().status == "completed"
    assert script.bodies[0]["model"] == "gpt-6-mini" and account.model == "gpt-6-mini"


def test_a_stream_without_response_completed_is_not_a_success() -> None:
    script = _Script(_sse({"type": "response.output_text.delta", "delta": "Half"}))
    result = _session(script).run()
    assert result.status == "error" and "before it was complete" in result.error


# -- approvals -------------------------------------------------------------------- #


def test_a_tool_call_goes_through_the_approval_path() -> None:
    log: list[str] = []
    script = _Script(_call("call_9", "doc_mark", {}), _answer("Marked it."))
    approver = _Approver(ApprovalChoice.ONCE)
    runner = AppTaskRunner(_harness(script), approver, _SPEC, tools=lambda: _app_tools(log))

    outcome = runner.run("Mark it")

    assert approver.asked == ["Mark the shopping list as counted."]
    assert log == ["marked"]
    assert outcome.summary == "Done. 1 change made: Marked the document."
    assert script.bodies[1]["input"][-1] == {
        "type": "function_call_output",
        "call_id": "call_9",
        "output": "Marked.",
    }


def test_a_denied_tool_call_never_runs_and_the_model_is_told() -> None:
    log: list[str] = []
    script = _Script(_call("call_9", "doc_mark", {}), _answer("I did not mark it."))
    approver = _Approver(ApprovalChoice.DENY)
    runner = AppTaskRunner(_harness(script), approver, _SPEC, tools=lambda: _app_tools(log))

    outcome = runner.run("Mark it")

    assert approver.asked == ["Mark the shopping list as counted."]
    assert log == []
    assert outcome.summary == "Done. Nothing was changed. 1 proposed step was not taken."
    told = script.bodies[1]["input"][-1]
    assert told["type"] == "function_call_output" and told["call_id"] == "call_9"
    assert told["output"] and told["output"] != "Marked."


# -- OpenAI's refusals -------------------------------------------------------------- #


def test_the_usage_limit_is_a_pause_with_no_guessed_reset(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger=_LOGGER)
    script = _Script(_refused(429, "subscription_sharing_usage_limit_exceeded"))
    result = _session(script).run()

    assert result.status == "error" and result.error_code == "QUILL-AI-CHATGPT-LIMIT"
    assert result.reset_at == ""
    assert len(script.bodies) == 1  # final: never asked again
    settled = settle(
        result.status, result.error, result.error_code, acted=False, reset_at=result.reset_at
    )
    assert settled.status == "paused"  # the limit path, and its sound
    assert explain(result.error, result.error_code).is_limit
    assert _log_lines(caplog)[-2:] == [
        f"{LOG_PREFIX} OpenAI error subscription_sharing_usage_limit_exceeded; error.param: none.",
        f"{LOG_PREFIX} turn ended (error, QUILL-AI-CHATGPT-LIMIT); "
        "QUILL tool calls in this turn: 0.",
    ]


def test_an_unsupported_capability_logs_its_param(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger=_LOGGER)
    script = _Script(_refused(400, "subscription_sharing_unsupported_capability", "tools[0]"))
    result = _session(script).run()

    assert result.error_code == "QUILL-AI-CHATGPT-UNSUPPORTED" and len(script.bodies) == 1
    found = explain(result.error, result.error_code)
    assert found.sentence.startswith("ChatGPT refused the request")
    assert (
        f"{LOG_PREFIX} OpenAI error subscription_sharing_unsupported_capability; "
        "error.param: tools[0]."
    ) in _log_lines(caplog)


def test_a_route_openai_does_not_support_is_said_plainly(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger=_LOGGER)
    script = _Script(_refused(403, "subscription_sharing_route_not_supported"))
    result = _session(script).run()

    assert result.error_code == "QUILL-AI-CHATGPT-ROUTE" and len(script.bodies) == 1
    found = explain(result.error, result.error_code)
    assert found.sentence.startswith("OpenAI does not let a ChatGPT plan be used this way")
    assert "Nothing was retried." in found.remedy
    assert any("subscription_sharing_route_not_supported" in line for line in _log_lines(caplog))


# -- Stop ----------------------------------------------------------------------------- #


def test_stop_mid_turn_closes_the_stream_and_ends_cancelled(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger=_LOGGER)
    holder: dict[str, Any] = {}

    def streaming():
        yield from _sse({"type": "response.output_text.delta", "delta": "Count"})
        holder["session"].cancel()  # Stop pressed while the answer arrives
        yield from _answer("ing...")

    script = _Script(streaming)
    session = _session(script)
    holder["session"] = session

    result = session.run()

    assert result.status == "cancelled"
    assert len(script.bodies) == 1
    assert _log_lines(caplog)[-1] == (
        f"{LOG_PREFIX} turn ended (stopped); QUILL tool calls in this turn: 0."
    )


# -- Do a Project Task ------------------------------------------------------------ #


class _ProjectUi:
    def __init__(self) -> None:
        self.reviews = 0

    def review(self, _changes: Any) -> bool:
        self.reviews += 1
        return True

    def approve_command(self, _assessment: Any, _question: str) -> str:
        return "deny"

    def keep_waiting(self, _seconds: float) -> bool:
        return False

    def keep_going(self, _steps: int) -> bool:
        return False

    def plan_ready(self, _steps: list[str]) -> None:
        pass

    def note(self, _text: str) -> None:
        pass

    def command_done(self, _sentence: str, _output: Path, ok: bool = True) -> None:
        pass

    def files_changed(self, _paths: list[Path]) -> None:
        pass


def test_a_project_task_on_the_plan_reads_and_edits_through_review(tmp_path: Path) -> None:
    from quill.core.ai.project import Project
    from quill.core.ai.project_task import ProjectTaskRunner

    root = tmp_path / "sample"
    root.mkdir()
    (root / "cli.py").write_text("def add(a, b):\n    return a - b\n", encoding="utf-8")
    edit = {
        "path": "cli.py",
        "edits": [{"old": "return a - b", "new": "return a + b"}],
        "reason": "add should add.",
    }
    script = _Script(
        _call("call_r", "project_read", {"path": "cli.py"}),
        _call("call_e", "project_edit", edit),
        _answer("Fixed add."),
    )
    ui = _ProjectUi()
    runner = ProjectTaskRunner(
        harness=_harness(script),
        approver=_Approver(ApprovalChoice.ONCE),
        project=Project(root),
        ui=ui,
        data_dir=tmp_path / "data",
    )

    outcome = runner.finish(runner.start("Make add add.").run())

    assert (root / "cli.py").read_text(encoding="utf-8") == "def add(a, b):\n    return a + b\n"
    assert ui.reviews == 1 and "Changed cli.py" in outcome.summary
    assert len(script.bodies) == 3
    tools = {t["name"] for t in script.bodies[0]["tools"]}
    assert {"project_read", "project_edit"} <= tools
    assert all(t["type"] == "function" for t in script.bodies[0]["tools"])
    read_back = script.bodies[1]["input"][-1]
    assert read_back["type"] == "function_call_output" and "return a - b" in read_back["output"]
