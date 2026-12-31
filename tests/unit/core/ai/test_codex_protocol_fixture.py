"""Protocol drift: the pinned Codex binary's recorded messages against QUILL (#2570).

The pinned ``codex-app-server.exe`` has no ``generate-json-schema`` subcommand,
so nothing generated says what its protocol is. ``fixtures/codex_protocol.json``
is the record instead: every message the real binary exchanged with QUILL's
client for the handshake, a thread, a tool call, both built-in approvals, a
steer, an interrupt, a refused sign-in, a resume and rate limits. It is made
by ``scripts/record_codex_protocol.py`` (no account, no network).

Three things can drift apart, and each has its test here:

- **The pin and the fixture.** A new pin without a new recording fails.
- **QUILL and the fixture.** Every field QUILL reads must be where the binary
  put it, and every request QUILL sends must be one the binary took.
- **The fake and the fixture.** ``codex_fake_app_server.py`` is hand-written;
  the engine tests are only as true as it is. Everything the fake says must be
  something the real binary said, in the same place and of the same type.

So a protocol change fails a test at the pin bump, not a turn in front of a
person who cannot see why an approval never arrived.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.codex_binary import CODEX_APP_SERVER_SHA256, CODEX_VERSION
from quill.core.ai.vendor_tools import permission_kinds
from tests.unit.core.ai import test_codex_engine as kit

HERE = Path(__file__).parent
FIXTURE = HERE / "fixtures" / "codex_protocol.json"
REPO = Path(__file__).resolve().parents[4]


def _load_recorder() -> Any:
    path = REPO / "scripts" / "record_codex_protocol.py"
    spec = importlib.util.spec_from_file_location("record_codex_protocol", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


RECORDER = _load_recorder()
RECORDED = json.loads(FIXTURE.read_text(encoding="utf-8"))
SHAPES: dict[str, dict[str, list[str]]] = RECORDER.shapes(RECORDED["messages"])


def _messages(sender: str, kind: str, method: str) -> list[dict[str, Any]]:
    return [
        entry["message"]
        for entry in RECORDED["messages"]
        if (entry["from"], entry["kind"], entry.get("method", "")) == (sender, kind, method)
    ]


# -- the pin and the fixture ---------------------------------------------------- #


def test_the_fixture_was_recorded_from_the_binary_this_build_pins() -> None:
    header = RECORDED["header"]
    assert header["codex_version"] == CODEX_VERSION, (
        "The pin moved. Record the protocol again: python scripts/record_codex_protocol.py "
        "(docs/engineering/codex-pin-bump.md)."
    )
    assert header["codex_app_server_sha256"] == CODEX_APP_SERVER_SHA256
    assert header["made"] and "Recorded from the real binary" in header["how"]


def test_the_recording_holds_nothing_from_the_machine_that_made_it() -> None:
    raw = FIXTURE.read_text(encoding="utf-8")
    assert "Users\\\\" not in raw and "/Users/" not in raw
    assert RECORDER.FAKE_TOKEN not in raw
    assert not RECORDER._UUID.search(raw)


# -- one test for each message QUILL depends on ---------------------------------- #

#: ``(who sent it, kind, method)``: the issue's list, and the answers to each.
REQUIRED = [
    ("client", "request", "initialize"),
    ("server", "response", "initialize"),
    ("client", "notification", "initialized"),
    ("client", "request", "thread/start"),
    ("server", "response", "thread/start"),
    ("client", "request", "turn/start"),
    ("server", "response", "turn/start"),
    ("server", "notification", "turn/started"),
    ("server", "notification", "item/agentMessage/delta"),
    ("server", "notification", "item/started"),
    ("server", "notification", "item/completed"),
    ("server", "notification", "thread/tokenUsage/updated"),
    ("server", "notification", "turn/completed"),
    ("server", "request", "item/tool/call"),
    ("client", "response", "item/tool/call"),
    ("server", "request", "item/commandExecution/requestApproval"),
    ("client", "response", "item/commandExecution/requestApproval"),
    ("server", "request", "item/fileChange/requestApproval"),
    ("client", "response", "item/fileChange/requestApproval"),
    ("client", "request", "turn/steer"),
    ("server", "response", "turn/steer"),
    ("client", "request", "turn/interrupt"),
    ("server", "response", "turn/interrupt"),
    ("client", "request", "thread/resume"),
    ("server", "response", "thread/resume"),
    ("client", "request", "account/rateLimits/read"),
    ("server", "notification", "account/rateLimits/updated"),
]


@pytest.mark.parametrize(("sender", "kind", "method"), REQUIRED)
def test_the_recording_has_each_message_quill_depends_on(
    sender: str, kind: str, method: str
) -> None:
    assert _messages(sender, kind, method), f"not recorded: {sender} {kind} {method}"


#: Every field QUILL reads, as ``(shape, path, JSON type)``. The module that
#: reads it is named, so a failure says where to look.
READS = [
    # codex_app_server.py: _thread_id, turn_start
    ("server response thread/start", "result.thread.id", "string"),
    ("server response thread/resume", "result.thread.id", "string"),
    ("server response turn/start", "result.turn.id", "string"),
    # harness/codex.py: _on_notification
    ("server notification item/agentMessage/delta", "params.delta", "string"),
    ("server notification item/completed", "params.item.type", "string"),
    ("server notification item/completed", "params.item.text", "string"),
    ("server notification turn/completed", "params.turn.status", "string"),
    ("server notification turn/completed", "params.turn.error.message", "string"),
    (
        "server notification thread/tokenUsage/updated",
        "params.tokenUsage.last.inputTokens",
        "number",
    ),
    (
        "server notification thread/tokenUsage/updated",
        "params.tokenUsage.last.outputTokens",
        "number",
    ),
    ("server notification account/rateLimits/updated", "params.rateLimits", "object"),
    # harness/codex.py: _tool_call
    ("server request item/tool/call", "params.tool", "string"),
    ("server request item/tool/call", "params.arguments", "object"),
    ("server request item/tool/call", "params.callId", "string"),
    # harness/codex_requests.py: approval_detail, remember_item
    ("server request item/commandExecution/requestApproval", "params.command", "string"),
    ("server request item/fileChange/requestApproval", "params.itemId", "string"),
    ("server notification item/started", "params.item.id", "string"),
    ("server notification item/started", "params.item.changes[].path", "string"),
    ("server notification item/started", "params.item.changes[].kind.type", "string"),
]


@pytest.mark.parametrize(("shape", "path", "kind"), READS)
def test_every_field_quill_reads_is_where_the_binary_puts_it(
    shape: str, path: str, kind: str
) -> None:
    assert shape in SHAPES, shape
    assert kind in SHAPES[shape].get(path, []), (shape, path, SHAPES[shape].get(path))


def test_the_turn_endings_quill_tells_apart_are_the_ones_the_binary_sends() -> None:
    endings = {
        m["params"]["turn"]["status"] for m in _messages("server", "notification", "turn/completed")
    }
    assert endings == {"completed", "interrupted", "failed"}
    failed = next(
        m["params"]["turn"]
        for m in _messages("server", "notification", "turn/completed")
        if m["params"]["turn"]["status"] == "failed"
    )
    # A refused sign-in, as the binary reports it, is still read as one.
    from quill.core.ai.harness.codex import LIMIT_SENTENCE
    from quill.core.ai.harness.codex_errors import SIGNED_OUT, turn_outcome

    assert turn_outcome(failed, LIMIT_SENTENCE) == ("unauthorized", SIGNED_OUT)


def test_quills_answers_were_taken_by_the_binary() -> None:
    """The tool result and the two declines, as QUILL words them, ended their items."""
    from quill.core.ai.family_tools import ToolCallResult, codex_tool_response
    from quill.core.ai.harness import codex as harness

    tool = _messages("client", "response", "item/tool/call")[0]["result"]
    assert set(tool) == set(codex_tool_response(ToolCallResult(text="x", ok=True)))
    for method in ("item/commandExecution/requestApproval", "item/fileChange/requestApproval"):
        answer = _messages("client", "response", method)[0]["result"]
        assert answer == harness._DECLINE_ANSWERS[method]
    declined = [
        m["params"]["item"]
        for m in _messages("server", "notification", "item/completed")
        if m["params"]["item"]["type"] in ("commandExecution", "fileChange")
    ]
    assert {item["type"] for item in declined} == {"commandExecution", "fileChange"}
    assert {item["status"] for item in declined} == {"declined"}


def test_the_file_change_approval_names_its_files_only_through_its_item() -> None:
    """Why ``remember_item`` exists: the approval itself carries no file and no reason."""
    from quill.core.ai.harness.codex_requests import approval_detail, remember_item

    request = _messages("server", "request", "item/fileChange/requestApproval")[0]["params"]
    assert not request.get("reason") and "command" not in request
    items: dict[str, str] = {}
    for started in _messages("server", "notification", "item/started"):
        remember_item(items, started["params"])
    detail = approval_detail(request, items)
    assert detail.startswith("new file ") and detail.endswith("recorded.txt")
    command = _messages("server", "request", "item/commandExecution/requestApproval")[0]["params"]
    assert "echo recorded" in approval_detail(command, items)


# -- the tools the model is offered (G3) ------------------------------------------- #

#: What the pinned binary offers the model besides QUILL's own tools, with every
#: QUILL switch as it is. This is the recorded state, **not** what gate G3 asks
#: for (only QUILL's tools): it is frozen here so that any change at a pin bump
#: is seen, and the finding is written up in docs/engineering/codex-pin-bump.md.
ENGINE_TOOLS_OFFERED = [
    "collaboration.followup_task",
    "collaboration.interrupt_agent",
    "collaboration.list_agents",
    "collaboration.send_message",
    "collaboration.spawn_agent",
    "collaboration.wait_agent",
    "functions.exec",
    "functions.request_user_input",
    "functions.request_user_input_async",
    "functions.wait",
]
ENGINE_TOOLS_INSIDE_EXEC = [
    "apply_patch",
    "clock__curr_time",
    "list_mcp_resource_templates",
    "list_mcp_resources",
    "read_mcp_resource",
]
#: What a project that turned on Codex's own shell adds (decision 4).
SHELL_TOOLS_INSIDE_EXEC = ["exec_command", "write_stdin"]


@pytest.mark.parametrize("flow", ["tool", "hang", "unauthorized", "shell", "patch"])
def test_the_tools_offered_to_the_model_are_the_ones_on_record(flow: str) -> None:
    offered = RECORDED["model_tools_offered"][flow]
    assert offered["offered"] == ENGINE_TOOLS_OFFERED
    inside = set(offered["declared_inside_exec"])
    assert RECORDER.TOOL_NAME in inside  # QUILL's own tool reaches the model
    extra = sorted(inside - {RECORDER.TOOL_NAME})
    vendor_shell = flow in ("shell", "patch")
    assert extra == sorted(
        ENGINE_TOOLS_INSIDE_EXEC + (SHELL_TOOLS_INSIDE_EXEC if vendor_shell else [])
    )


# -- QUILL's client and the fixture ------------------------------------------------- #


def _client_requests(tmp_path: Path) -> list[dict[str, Any]]:
    """Every message QUILL's real client sends, over the fake, across the scenarios."""
    sent: list[dict[str, Any]] = []

    def run(name: str, scenario: str, **kw: Any) -> kit.Child:
        base = tmp_path / name
        base.mkdir()
        child = kit.Child(base, scenario, tool=kw.pop("tool", ""))
        registry = kw.pop("registry", None) or kit._registry(base)
        session, _folders = kit._session(base, child, registry=registry, **kw)
        if scenario == "hang":
            runner = threading.Thread(target=session.run)
            runner.start()
            deadline = time.monotonic() + 30
            while not child.received("turn/start") and time.monotonic() < deadline:
                time.sleep(0.02)
            # The child has the request before the session has the turn: steer says
            # False until then.
            while not session.steer("Also check the gain.") and time.monotonic() < deadline:
                time.sleep(0.02)
            while not child.received("turn/steer") and time.monotonic() < deadline:
                time.sleep(0.02)
            session.cancel()
            runner.join(timeout=5)
        else:
            session.run()
        sent.extend(e["in"] for e in child.entries() if "in" in e)
        return child

    run("answer", "answer")
    run("tool", "tool", tool="studio_read_levels", registry=None)
    run("renew", "unauthorized_once", tokens=["old-token", "old-token", "new-token"])
    run("stop", "hang")
    vendor = kit._registry(tmp_path)
    vendor.vendor_tools = frozenset({"commandExecution", "fileChange"})
    vendor.vendor_kinds = permission_kinds("codex", vendor.vendor_tools)
    run("shell", "approval", registry=vendor, approver=kit.Approver(ApprovalChoice.DENY))
    run("write", "file_approval", registry=vendor, approver=kit.Approver(ApprovalChoice.DENY))
    return sent


def test_quill_sends_only_what_the_binary_took(tmp_path: Path) -> None:
    sent = _client_requests(tmp_path)
    methods = {m["method"] for m in sent if "method" in m}
    assert methods >= {
        "initialize",
        "initialized",
        "thread/start",
        "thread/resume",
        "turn/start",
        "turn/steer",
        "turn/interrupt",
        "account/rateLimits/read",
    }
    problems: list[str] = []
    for message in sent:
        if "method" not in message:
            continue
        kind = "request" if "id" in message else "notification"
        shape = f"client {kind} {message['method']}"
        if shape not in SHAPES:
            problems.append(f"QUILL sends {message['method']}, which was never recorded")
            continue
        seen: dict[str, set[str]] = {}
        RECORDER._paths({k: v for k, v in message.items() if k not in ("id", "method")}, "", seen)
        for path, kinds in seen.items():
            if path.startswith(("params.config.", "params.dynamicTools[].inputSchema.")):
                continue  # free-form maps: the switches and each tool's own schema
            known = SHAPES[shape].get(path)
            if known is None:
                problems.append(f"{shape}: QUILL sends {path}, which was never recorded")
            elif not kinds <= set(known):
                problems.append(f"{shape}: {path} is {sorted(kinds)}, recorded as {known}")
    assert not problems, "\n".join(problems)


def test_no_request_quill_sends_was_refused_by_the_binary() -> None:
    """Rate limits are the one refusal on record, and only for want of a sign-in."""
    refused = sorted({
        entry["method"] for entry in RECORDED["messages"] if entry["kind"] == "error"
    })
    assert refused == ["account/rateLimits/read"]
    error = _messages("server", "error", "account/rateLimits/read")[0]["error"]
    assert "authentication required" in error["message"]


# -- the fake and the fixture ----------------------------------------------------------- #

#: What the fake says that a recording without a sign-in cannot confirm.
UNRECORDABLE = {
    "server response account/rateLimits/read": (
        "The plan's rate limits need a real ChatGPT sign-in; the recording holds the "
        "binary's refusal. The same object arrives in account/rateLimits/updated, which "
        "is recorded, and the fake's answer is checked against that below."
    ),
}


def _drive_fake(tmp_path: Path, scenario: str, token: str = "new-token") -> list[dict[str, Any]]:
    """Run the fake through one scripted turn; return every message it sent."""
    env = dict(os.environ)
    env.update({
        "FAKE_CODEX_SCENARIO": scenario,
        "FAKE_CODEX_TOOL": "studio_read_levels",
        "ACCESS_TOKEN": token,
        "CODEX_HOME": str(tmp_path / f"home-{scenario}"),
        "FAKE_CODEX_LOG": "",
    })
    proc = subprocess.Popen(  # noqa: S603 - this interpreter, the test's own fake
        [sys.executable, "-I", str(kit.FAKE)],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env=env,
    )
    assert proc.stdin is not None and proc.stdout is not None
    said: list[dict[str, Any]] = []
    asked: dict[str, str] = {}
    ids = iter(range(1, 100))

    def send(message: dict[str, Any]) -> None:
        proc.stdin.write((json.dumps(message) + "\n").encode())
        proc.stdin.flush()

    def read() -> dict[str, Any]:
        line = proc.stdout.readline()
        assert line, f"the fake stopped early in {scenario}"
        message = json.loads(line)
        if "method" in message:
            kind = "request" if "id" in message else "notification"
            method = message["method"]
        else:
            kind = "error" if "error" in message else "response"
            method = asked.pop(str(message.get("id")), "")
        said.append({"from": "server", "kind": kind, "method": method, "message": message})
        return message

    def request(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        msg_id = next(ids)
        asked[str(msg_id)] = method
        send({"id": msg_id, "method": method, "params": params or {}})
        while True:
            message = read()
            if "method" not in message and message.get("id") == msg_id:
                return message

    try:
        request("initialize", {"clientInfo": {"name": "QUILL"}})
        send({"method": "initialized"})
        thread = request("thread/start", {})["result"]["thread"]["id"]
        request("thread/resume", {"threadId": thread})
        request("account/rateLimits/read")
        turn = request("turn/start", {"threadId": thread, "input": []})["result"]["turn"]["id"]
        if scenario == "hang":
            request("turn/steer", {"threadId": thread, "input": [], "expectedTurnId": turn})
            request("turn/interrupt", {"threadId": thread, "turnId": turn})
        while True:
            message = read()
            if "method" in message and "id" in message:  # a tool call or an approval
                send({"id": message["id"], "result": {"decision": "decline"}})
            if message.get("method") == "turn/completed":
                break
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)
    return said


FAKE_RUNS = [
    ("answer", "new-token"),
    ("tool", "new-token"),
    ("approval", "new-token"),
    ("file_approval", "new-token"),
    ("hang", "new-token"),
    ("unauthorized_once", "old-token"),
    ("tool_then_fail", "new-token"),
    ("elicitation", "new-token"),
    ("user_input", "new-token"),
]
#: Requests the fake sends that no recording without a tool server or a model
#: that asks can hold. They are named in test_engine_form_questions.py instead.
NOT_IN_THE_RECORDING = {"mcpServer/elicitation/request", "item/tool/requestUserInput"}


@pytest.mark.parametrize(("scenario", "token"), FAKE_RUNS)
def test_the_fake_says_nothing_the_pinned_binary_does_not(
    tmp_path: Path, scenario: str, token: str
) -> None:
    problems: list[str] = []
    for entry in _drive_fake(tmp_path, scenario, token):
        if entry["method"] in NOT_IN_THE_RECORDING:
            continue
        shape = f"server {entry['kind']} {entry['method']}"
        body = {k: v for k, v in entry["message"].items() if k not in ("id", "method")}
        if shape in UNRECORDABLE:
            limits = SHAPES["server notification account/rateLimits/updated"]
            assert "params.rateLimits.primary" in limits
            assert set(body["result"]) == {"rateLimits"}
            continue
        if shape not in SHAPES:
            problems.append(f"the fake sends {shape}; the binary never did")
            continue
        seen: dict[str, set[str]] = {}
        RECORDER._paths(body, "", seen)
        for path, kinds in seen.items():
            known = SHAPES[shape].get(path)
            if known is None:
                problems.append(f"{shape}: the fake has {path}; the binary does not")
            elif not kinds <= set(known) and set(known) != {"null"}:
                problems.append(f"{shape}: {path} is {sorted(kinds)}; the binary sends {known}")
    assert not problems, "\n".join(problems)


def test_the_fake_ends_turns_only_in_ways_the_binary_does(tmp_path: Path) -> None:
    recorded = {
        m["params"]["turn"]["status"] for m in _messages("server", "notification", "turn/completed")
    }
    for scenario, token in FAKE_RUNS:
        for entry in _drive_fake(tmp_path, scenario, token):
            if entry["method"] == "turn/completed" and entry["kind"] == "notification":
                assert entry["message"]["params"]["turn"]["status"] in recorded, scenario
