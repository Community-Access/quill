"""Record what the pinned Codex app-server says on the wire, for the drift test (#2570).

    python scripts/record_codex_protocol.py            # write the fixture
    python scripts/record_codex_protocol.py --check    # compare, change nothing
    python scripts/record_codex_protocol.py --binary <path to codex-app-server.exe>

The pinned ``codex-app-server.exe`` has no ``generate-json-schema`` subcommand,
so there is no schema to diff when the pin moves. This script makes the next
best thing: it starts the real binary exactly the way QUILL does
(:func:`quill.core.ai.codex_app_server.command_line` and ``child_env``), walks
it through the messages QUILL depends on, and writes every message both ways
to ``tests/unit/core/ai/fixtures/codex_protocol.json``.
``tests/unit/core/ai/test_codex_protocol_fixture.py`` then fails when QUILL's
client, or the hand-written fake the engine tests use, disagrees with it.

**No account, no network, nothing downloaded.** The binary must already be
staged (``python scripts/fetch_build_deps.py --only codex``) and must match the
pin in :mod:`quill.core.ai.codex_binary`, or this script refuses. The model is
not OpenAI's: the child's provider address is pointed at a small server on
127.0.0.1 inside this script, which plays a fixed script (call a tool, answer,
hang, refuse the sign-in). The token is a made-up string. The proxy variables
are pointed at a closed loopback port, so a request the child tries to make
anywhere else fails on this machine.

What a loopback model cannot show is recorded as what it is: the plan's rate
limits need a real ChatGPT sign-in, so ``account/rateLimits/read`` is recorded
as the refusal the binary gives without one.

Run it again after every pin bump (``docs/engineering/codex-pin-bump.md``).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO))

from quill.core.ai.codex_app_server import (  # noqa: E402
    PROVIDER_ID,
    child_env,
    command_line,
    thread_config,
)
from quill.core.ai.codex_binary import (  # noqa: E402
    CODEX_APP_SERVER_EXE,
    CODEX_APP_SERVER_SHA256,
    CODEX_VERSION,
    codex_app_server_matches_pin,
    find_codex_app_server,
)

FIXTURE = _REPO / "tests" / "unit" / "core" / "ai" / "fixtures" / "codex_protocol.json"
TOOL_NAME = "doc_read_document"
DYNAMIC_TOOLS = [
    {
        "name": TOOL_NAME,
        "description": "Read the document.",
        "inputSchema": {
            "type": "object",
            "properties": {"what": {"type": "string"}},
            "required": [],
        },
    }
]
FAKE_TOKEN = "recorder-token-not-a-real-sign-in"
#: A closed loopback port: anything the child sends through a proxy stops here.
DEAD_PROXY = "http://127.0.0.1:9"
WAIT = 30.0


# -- the loopback model --------------------------------------------------------- #


def _sse(handler: BaseHTTPRequestHandler, events: list[dict[str, Any]]) -> None:
    for event in events:
        chunk = f"event: {event['type']}\ndata: {json.dumps(event)}\n\n".encode()
        handler.wfile.write(chunk)
        handler.wfile.flush()


def _usage() -> dict[str, Any]:
    return {
        "input_tokens": 120,
        "input_tokens_details": {"cached_tokens": 0},
        "output_tokens": 30,
        "output_tokens_details": {"reasoning_tokens": 0},
        "total_tokens": 150,
    }


def _completed(response_id: str) -> dict[str, Any]:
    return {"type": "response.completed", "response": {"id": response_id, "usage": _usage()}}


def _message(text: str) -> list[dict[str, Any]]:
    item = {
        "type": "message",
        "role": "assistant",
        "id": "msg_1",
        "content": [{"type": "output_text", "text": text}],
    }
    half = len(text) // 2
    return [
        {"type": "response.created", "response": {"id": "resp_msg"}},
        {
            "type": "response.output_item.added",
            "output_index": 0,
            "item": {**item, "content": []},
        },
        *(
            {
                "type": "response.output_text.delta",
                "item_id": "msg_1",
                "output_index": 0,
                "content_index": 0,
                "delta": part,
            }
            for part in (text[:half], text[half:])
        ),
        {"type": "response.output_item.done", "output_index": 0, "item": item},
        _completed("resp_msg"),
    ]


def _call(name: str, arguments: dict[str, Any], *, kind: str = "function_call") -> list[dict]:
    item: dict[str, Any] = {"type": kind, "id": "fc_1", "call_id": "call_1", "name": name}
    if kind == "custom_tool_call":
        item["input"] = arguments["input"]
    else:
        item["arguments"] = json.dumps(arguments)
    return [
        {"type": "response.created", "response": {"id": "resp_call"}},
        {"type": "response.output_item.done", "output_index": 0, "item": item},
        _completed("resp_call"),
    ]


class Model:
    """The scripted model, and a note of every tool list it was offered (G3)."""

    def __init__(self) -> None:
        self.offered: dict[str, dict[str, list[str]]] = {}
        self.release = threading.Event()
        self.hanging = threading.Event()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args: Any) -> None:
                pass

            def do_GET(self) -> None:
                self.send_response(404)
                self.end_headers()

            def do_POST(self) -> None:
                size = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(size)
                encoding = self.headers.get("Content-Encoding", "")
                if encoding == "zstd":  # not used with these switches; say so plainly
                    self.send_response(415)
                    self.end_headers()
                    return
                body = json.loads(raw or b"{}")
                outer.respond(self, body)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._server.daemon_threads = True
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}/v1"

    def close(self) -> None:
        self.release.set()
        self._server.shutdown()

    def respond(self, handler: BaseHTTPRequestHandler, body: dict[str, Any]) -> None:
        text = json.dumps(body.get("input", []))
        marks = re.findall(r"SCENARIO:([a-z_]+)", text)
        scenario = marks[-1] if marks else "answer"
        offered = _offered(body)
        names = offered["offered"] + offered["declared_inside_exec"]
        self.offered.setdefault(scenario, offered)
        answered = text.rfind("_output") > text.rfind(f"SCENARIO:{scenario}")
        if scenario == "unauthorized":
            payload = json.dumps({"error": {"message": "Unauthorized", "code": "invalid_token"}})
            handler.send_response(401)
            handler.send_header("Content-Type", "application/json")
            handler.send_header("Content-Length", str(len(payload)))
            handler.end_headers()
            handler.wfile.write(payload.encode())
            return
        handler.send_response(200)
        handler.send_header("Content-Type", "text/event-stream")
        handler.end_headers()
        if scenario == "hang":
            _sse(handler, [{"type": "response.created", "response": {"id": "resp_hang"}}])
            self.hanging.set()
            self.release.wait(WAIT)
            return
        if answered or scenario == "answer":
            _sse(handler, _message("Hello"))
        elif scenario == "tool":
            _sse(handler, _call(TOOL_NAME, {"what": "levels"}))
        elif scenario == "shell":
            if "exec_command" in names:
                _sse(handler, _call("exec_command", {"cmd": "echo recorded"}))
            else:
                _sse(handler, _call("shell", {"command": ["cmd", "/c", "echo", "recorded"]}))
        elif scenario == "patch":
            patch = "*** Begin Patch\n*** Add File: recorded.txt\n+recorded\n*** End Patch\n"
            _sse(handler, _call("apply_patch", {"input": patch}, kind="custom_tool_call"))
        else:
            _sse(handler, _message("Hello"))


_DECLARED = re.compile(r"### `([A-Za-z0-9_]+)`")


def _offered(body: dict[str, Any]) -> dict[str, list[str]]:
    """Every tool the binary put in front of the model in one request (G3).

    ``offered`` is what the model can call by name: the request's ``tools``
    and any ``additional_tools`` item in its input, a namespace written as
    ``namespace.tool``. ``declared_inside_exec`` is what the ``exec`` tool's
    own description says can be reached from inside it.
    """
    offered: list[str] = []
    declared: set[str] = set()

    def walk(tools: list[dict[str, Any]], prefix: str = "") -> None:
        for tool in tools:
            name = str(tool.get("name") or tool.get("type") or "?")
            if tool.get("type") == "namespace":
                walk(tool.get("tools") or [], f"{name}.")
                continue
            offered.append(prefix + name)
            declared.update(_DECLARED.findall(str(tool.get("description", ""))))

    walk(body.get("tools") or [])
    for item in body.get("input") or []:
        if isinstance(item, dict) and item.get("type") == "additional_tools":
            walk(item.get("tools") or [])
    return {"offered": sorted(offered), "declared_inside_exec": sorted(declared)}


# -- the child ------------------------------------------------------------------- #


class Child:
    """The real app-server, with every message both ways written down."""

    def __init__(self, binary: Path, home: Path, work: Path, base_url: str, log: list) -> None:
        argv = [
            *command_line(binary),
            "-c",
            f'model_providers.{PROVIDER_ID}.base_url="{base_url}"',
        ]
        env = child_env(FAKE_TOKEN, home)
        env.update({"HTTPS_PROXY": DEAD_PROXY, "HTTP_PROXY": DEAD_PROXY, "ALL_PROXY": DEAD_PROXY})
        env["NO_PROXY"] = "127.0.0.1,localhost"
        self._proc = subprocess.Popen(  # noqa: S603 - the pinned, hash-checked binary
            argv,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            cwd=str(work),
            env=env,
        )
        self._log = log
        self._ids = iter(range(1, 10_000))
        #: Which method each open request named, so its answer can be filed under it.
        self._asked: dict[tuple[str, str], str] = {}
        self._inbox: queue.Queue[dict[str, Any]] = queue.Queue()
        self.flow = ""
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        assert self._proc.stdout is not None
        for line in self._proc.stdout:
            try:
                message = json.loads(line)
            except ValueError:
                continue
            self._inbox.put(message)

    def _note(self, direction: str, message: dict[str, Any]) -> None:
        entry: dict[str, Any] = {"flow": self.flow, "from": direction}
        if "method" in message:
            entry["kind"] = "request" if "id" in message else "notification"
            entry["method"] = message["method"]
            if "id" in message:
                self._asked[direction, str(message["id"])] = message["method"]
        else:
            other = "server" if direction == "client" else "client"
            entry["kind"] = "error" if "error" in message else "response"
            entry["method"] = self._asked.pop((other, str(message.get("id"))), "")
        entry["message"] = message
        self._log.append(entry)

    def send(self, message: dict[str, Any]) -> None:
        assert self._proc.stdin is not None
        self._note("client", message)
        self._proc.stdin.write((json.dumps(message) + "\n").encode())
        self._proc.stdin.flush()

    def next(self, timeout: float = WAIT) -> dict[str, Any]:
        message = self._inbox.get(timeout=timeout)
        self._note("server", message)
        return message

    def request(self, method: str, params: dict[str, Any] | None) -> dict[str, Any]:
        """Send a request and read on until its answer; server requests are returned to."""
        msg_id = next(self._ids)
        body: dict[str, Any] = {"id": msg_id, "method": method}
        if params is not None:
            body["params"] = params
        self.send(body)
        while True:
            message = self.next()
            if "method" not in message and message.get("id") == msg_id:
                return message

    def until(self, method: str, on_request: Any = None) -> dict[str, Any]:
        """Read until the notification *method*; answer server requests on the way."""
        while True:
            message = self.next()
            if "method" in message and "id" in message and on_request is not None:
                self.send({"id": message["id"], **on_request(message)})
            if message.get("method") == method and "id" not in message:
                return message

    def drain(self, seconds: float = 1.0) -> None:
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            try:
                self.next(timeout=0.2)
            except queue.Empty:
                continue

    def close(self) -> None:
        try:
            if self._proc.stdin is not None:
                self._proc.stdin.close()
            self._proc.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self._proc.kill()


def _answer(message: dict[str, Any]) -> dict[str, Any]:
    """QUILL's own answers: the tool result shape, and a decline for a built-in."""
    method = message["method"]
    if method == "item/tool/call":
        return {
            "result": {
                "contentItems": [{"type": "inputText", "text": "Peaks at minus 12 dB."}],
                "success": True,
            }
        }
    if method in ("item/commandExecution/requestApproval", "item/fileChange/requestApproval"):
        return {"result": {"decision": "decline"}}
    if method in ("execCommandApproval", "applyPatchApproval"):
        return {"result": {"decision": "denied"}}
    if method == "mcpServer/elicitation/request":
        return {"result": {"action": "decline"}}
    return {"error": {"code": -32601, "message": "QUILL does not offer this."}}


def _thread_params(work: Path, *, shell: bool = False, write: bool = False) -> dict[str, Any]:
    """The same ``thread/start`` body ``CodexToolSession._build_thread_params`` sends."""
    config = thread_config()
    if shell:
        config = {**config, "features.shell_tool": True}
    return {
        "cwd": str(work),
        "approvalPolicy": "untrusted",
        "sandbox": "workspace-write" if write else "read-only",
        "ephemeral": False,
        "config": config,
        "dynamicTools": DYNAMIC_TOOLS,
        "developerInstructions": "Be brief.",
    }


def _turn(child: Child, thread_id: str, scenario: str) -> dict[str, Any]:
    child.flow = scenario
    text = f"SCENARIO:{scenario} Check my recording setup."
    return child.request(
        "turn/start", {"threadId": thread_id, "input": [{"type": "text", "text": text}]}
    )


def _handshake(child: Child, flow: str) -> None:
    child.flow = flow
    child.request(
        "initialize",
        {
            "clientInfo": {"name": "QUILL", "title": "QUILL", "version": "0.0.0"},
            "capabilities": {"experimentalApi": True},
        },
    )
    child.send({"method": "initialized"})


def record(binary: Path) -> dict[str, Any]:
    log: list[dict[str, Any]] = []
    model = Model()
    with tempfile.TemporaryDirectory(prefix="quill-codex-record-") as tmp:
        home, work = Path(tmp) / "home", Path(tmp) / "work"
        home.mkdir()
        work.mkdir()
        try:
            child = Child(binary, home, work, model.base_url, log)
            _handshake(child, "handshake")
            started = child.request("thread/start", _thread_params(work))
            thread_id = started["result"]["thread"]["id"]
            child.drain()
            child.flow = "rate_limits"
            child.request("account/rateLimits/read", None)

            _turn(child, thread_id, "tool")
            child.until("turn/completed", _answer)

            turn = _turn(child, thread_id, "hang")
            turn_id = turn["result"]["turn"]["id"]
            model.hanging.wait(WAIT)
            child.request(
                "turn/steer",
                {
                    "threadId": thread_id,
                    "input": [{"type": "text", "text": "Also check the gain."}],
                    "expectedTurnId": turn_id,
                },
            )
            child.request("turn/interrupt", {"threadId": thread_id, "turnId": turn_id})
            child.until("turn/completed", _answer)
            model.release.set()

            _turn(child, thread_id, "unauthorized")
            child.until("turn/completed", _answer)
            child.close()

            # A renewed sign-in: a new child, the same home, the thread resumed.
            child = Child(binary, home, work, model.base_url, log)
            _handshake(child, "resume")
            child.request("thread/resume", {**_thread_params(work), "threadId": thread_id})
            child.drain()
            child.close()

            # Decision 4: the engine's own shell, then its own file changes, each
            # turned on for the thread the way a project does, and each declined.
            child = Child(binary, home, work, model.base_url, log)
            _handshake(child, "vendor_handshake")
            shell = child.request("thread/start", _thread_params(work, shell=True))
            child.drain()
            _turn(child, shell["result"]["thread"]["id"], "shell")
            child.until("turn/completed", _answer)
            child.flow = "vendor_write_start"
            patch = child.request("thread/start", _thread_params(work, shell=True, write=True))
            child.drain()
            _turn(child, patch["result"]["thread"]["id"], "patch")
            child.until("turn/completed", _answer)
            child.close()
        finally:
            model.close()
        replacements = {
            str(home): "<home>",
            str(work): "<work>",
            str(Path(tmp)): "<tmp>",
            str(binary.resolve().parent): "<codex folder>",
            str(Path.home()): "<user folder>",  # last: the folders above are inside it
        }
    messages = [_scrub(entry, replacements) for entry in log]
    return {
        "header": {
            "what": "Every message the pinned Codex app-server exchanged with QUILL's client.",
            "how": (
                "Recorded from the real binary by scripts/record_codex_protocol.py. The model "
                "was a scripted server on 127.0.0.1; no account and no network were used."
            ),
            "made": _dt.date.today().isoformat(),
            "codex_version": CODEX_VERSION,
            "codex_app_server_sha256": CODEX_APP_SERVER_SHA256,
            "not_recorded": (
                "Rate limits for a signed-in plan: account/rateLimits/read is recorded as the "
                "refusal the binary gives without a ChatGPT sign-in."
            ),
        },
        "model_tools_offered": model.offered,
        "messages": messages,
    }


# -- making a recording repeatable ------------------------------------------------ #

_UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_STAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}[-:]\d{2}[-:]\d{2}(?:\.\d+)?Z?")
_DAY_PATH = re.compile(r"\d{4}[\\/]+\d{2}[\\/]+\d{2}")
_PORT = re.compile(r"127\.0\.0\.1:\d+")
_TIME_KEYS = ("At", "AtMs", "Ms", "At_ms")
_MACHINE_KEYS = {"serverName": "<machine>", "userAgent": "<user agent>"}


def _scrub(value: Any, replacements: dict[str, str], key: str = "") -> Any:
    """Take out what differs between two runs: ids, times, folders, this machine's name."""
    if isinstance(value, dict):
        return {k: _scrub(v, replacements, k) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub(v, replacements, key) for v in value]
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, (int, float)):
        return 0 if key.endswith(_TIME_KEYS) else value
    text = str(value)
    if key in _MACHINE_KEYS:
        return _MACHINE_KEYS[key]
    for old, new in replacements.items():
        for form in (old, old.replace("\\", "\\\\"), old.replace("\\", "/")):
            text = text.replace(form, new)
    text = _UUID.sub("<id>", text)
    text = _PORT.sub("127.0.0.1:<port>", text)
    text = _STAMP.sub("<time>", text)
    return _DAY_PATH.sub("<day>", text)


def _find_binary(given: str | None) -> Path | None:
    if given:
        return Path(given)
    staged = _REPO / "build" / "deps" / "codex" / CODEX_APP_SERVER_EXE
    if staged.is_file():
        return staged
    return find_codex_app_server()


def _render(fixture: dict[str, Any]) -> str:
    return json.dumps(fixture, indent=1, ensure_ascii=False) + "\n"


def _paths(value: Any, prefix: str, into: dict[str, set[str]]) -> None:
    """Every key path in *value* with the JSON type found there (a list is ``[]``)."""
    if isinstance(value, dict):
        into.setdefault(prefix, set()).add("object")
        for key, inner in value.items():
            _paths(inner, f"{prefix}.{key}" if prefix else key, into)
    elif isinstance(value, list):
        into.setdefault(prefix, set()).add("array")
        for inner in value:
            _paths(inner, f"{prefix}[]", into)
    else:
        kind = (
            "null"
            if value is None
            else "boolean"
            if isinstance(value, bool)
            else "number"
            if isinstance(value, (int, float))
            else "string"
        )
        into.setdefault(prefix, set()).add(kind)


def shapes(messages: list[dict[str, Any]]) -> dict[str, dict[str, list[str]]]:
    """What was said, without the order or the values: the drift test's view.

    One entry for each ``from kind method`` (an answer is filed under the
    method it answers), holding every key path seen in any such message and
    the JSON types seen there. Two recordings of the same binary give the same
    shapes even though their ids, timings and message order differ.
    """
    found: dict[str, dict[str, set[str]]] = {}
    for entry in messages:
        name = f"{entry['from']} {entry['kind']} {entry.get('method', '')}".strip()
        body = {k: v for k, v in entry["message"].items() if k not in ("id", "method")}
        _paths(body, "", found.setdefault(name, {}))
    return {
        name: {path: sorted(kinds) for path, kinds in sorted(paths.items())}
        for name, paths in sorted(found.items())
    }


def _comparable(fixture: dict[str, Any]) -> dict[str, Any]:
    header = {k: v for k, v in fixture.get("header", {}).items() if k != "made"}
    return {
        "header": header,
        "model_tools_offered": fixture.get("model_tools_offered"),
        "shapes": shapes(fixture.get("messages", [])),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--binary", help="codex-app-server.exe (default: the staged one)")
    parser.add_argument("--out", type=Path, default=FIXTURE)
    parser.add_argument("--check", action="store_true", help="compare; write nothing")
    args = parser.parse_args(argv)
    binary = _find_binary(args.binary)
    if binary is None or not binary.is_file():
        print(
            "No staged Codex app-server. Stage the pinned one first:\n"
            "  python scripts/fetch_build_deps.py --only codex\n"
            "Nothing was recorded, and nothing was downloaded."
        )
        return 2
    if not codex_app_server_matches_pin(binary):
        print(
            f"{binary} is not the pinned app-server (rust-v{CODEX_VERSION}).\n"
            "Update the pin in quill/core/ai/codex_binary.py first, or stage the pinned binary."
        )
        return 2
    fixture = record(binary)
    if args.check:
        if not args.out.is_file():
            print(f"No fixture at {args.out}.")
            return 1
        old = json.loads(args.out.read_text(encoding="utf-8"))
        if _comparable(old) == _comparable(fixture):
            print("The fixture matches the pinned binary.")
            return 0
        was, now = _comparable(old)["shapes"], _comparable(fixture)["shapes"]
        for name in sorted(set(was) | set(now)):
            if was.get(name) != now.get(name):
                print(f"  differs: {name}")
        print("The pinned binary no longer says what the fixture records. Run without --check.")
        return 1
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(_render(fixture), encoding="utf-8", newline="\n")
    print(f"Recorded {len(fixture['messages'])} messages to {args.out}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
