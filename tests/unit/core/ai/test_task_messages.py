"""Queue and steer, engine by engine, with fakes (#2549).

The queue is the window's and each engine asks it for the next message only
when a turn has ended; a steer joins the running turn at a step boundary, is
told back as taken, or comes back when the turn ended first -- and never
answers an approval. Loop (Ollama and the person's own AI), Codex and Claude
are here; Copilot's fake SDK lives in ``test_copilot_tool_session.py``.
"""

from __future__ import annotations

import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from quill.core.ai import task_messages as messages
from quill.core.ai.activity_log import ActivityLog
from quill.core.ai.agent_workdir import agent_folders
from quill.core.ai.approvals import ApprovalChoice
from quill.core.ai.family_tools import FamilyTool, FamilyToolRegistry
from quill.core.ai.harness import AgentSpec, AIContext
from quill.core.ai.harness.codex import CodexToolSession
from quill.core.ai.harness.loop_session import ChatStep, LoopToolSession
from quill.core.ai.permissions import PermissionBroker, PermissionCategory, RiskLevel
from quill.core.ai.task_messages import QueuedMessages
from quill.core.ai.tool_gateway import AgentIdentity

# -- the queue ------------------------------------------------------------------


def test_each_row_is_a_sentence_in_sending_order() -> None:
    queue = QueuedMessages()
    queue.add("Fix the tests too.")
    queue.add("Then update the README.")
    assert queue.rows() == [
        "Next, 1 of 2: Fix the tests too.",
        "Then, 2 of 2: Then update the README.",
    ]


def test_edit_delete_and_move_first_work_by_identity() -> None:
    queue = QueuedMessages()
    first = queue.add("one")
    second = queue.add("two")
    assert first is not None and second is not None
    assert queue.edit(second.ident, "  two, changed ")
    assert not queue.edit(second.ident, "   ")  # an empty edit changes nothing
    assert queue.move_first(second.ident)
    assert [i.text for i in queue.items()] == ["two, changed", "one"]
    removed = queue.delete(first.ident)
    assert removed is not None and removed.text == "one"
    assert queue.delete(first.ident) is None
    assert not queue.edit(first.ident, "gone")


def test_take_next_hands_out_in_order_and_reports_each() -> None:
    taken: list[str] = []
    queue = QueuedMessages(on_taken=taken.append)
    queue.add("one")
    queue.add("two")
    assert queue.take_next() == "one"
    assert queue.take_next() == "two"
    assert queue.take_next() is None
    assert taken == ["one", "two"]


def test_a_held_queue_keeps_every_message() -> None:
    queue = QueuedMessages()
    queue.add("kept")
    queue.hold()  # Stop
    assert queue.take_next() is None
    assert len(queue) == 1
    queue.release()
    assert queue.take_next() == "kept"


def test_the_echo_is_short_one_line_and_leaves_code_out() -> None:
    text = "Use this instead:\n```python\nprint('secret plan')\n```\nand keep going."
    said = messages.echo(text)
    assert "print" not in said and "\n" not in said
    assert said == "Use this instead: (code left out) and keep going."
    long = messages.echo("word " * 100)
    assert len(long) <= 84 and long.endswith("...")


def test_the_spoken_words_are_outcomes_and_never_the_message() -> None:
    assert messages.QUEUED == "Queued."
    assert messages.STEER_TAKEN_SAID == "Steering taken in."
    assert "back in the instruction field" in messages.returned(True)
    assert "queued instead" in messages.returned(False)
    assert messages.left_waiting(1) == "1 message was not sent, and still queued."
    assert messages.left_waiting(2) == "2 messages were not sent, and still queued."


# -- the loop engine (Ollama, the person's own AI) ---------------------------------


class _Approver:
    def __init__(self, choice: ApprovalChoice = ApprovalChoice.ONCE) -> None:
        self.choice = choice
        self.asked: list[str] = []
        self.waiting = threading.Event()
        self.release = threading.Event()
        self.block = False

    def ask(self, tool: FamilyTool, summary: str) -> ApprovalChoice:
        self.asked.append(summary)
        if self.block:
            self.waiting.set()
            self.release.wait(10)
        return self.choice


def _registry(tmp_path: Path, calls: list[dict[str, Any]]) -> FamilyToolRegistry:
    registry = FamilyToolRegistry(
        PermissionBroker(),
        ActivityLog(tmp_path / "activity.json"),
        AgentIdentity("agent", RiskLevel.LOW),
    )

    def handler(args: dict[str, Any]) -> str:
        calls.append(args)
        return "done"

    registry.register_app(
        "studio",
        [
            FamilyTool(
                name="studio.set_level",
                app="studio",
                description="Set a level.",
                parameters={"type": "object", "properties": {}},
                handler=handler,
                category=PermissionCategory.MODIFY_DOCUMENT,
                mutating=True,
            )
        ],
    )
    return registry


def _loop(tmp_path: Path, chat: Any, approver: Any = None, calls: Any = None) -> LoopToolSession:
    return LoopToolSession(
        agent=AgentSpec(id="a", display_name="A", system_prompt=""),
        ctx=AIContext(prompt="Start."),
        registry=_registry(tmp_path, calls if calls is not None else []),
        approver=approver or _Approver(),
        emit=lambda _e: None,
        chat=chat,
    )


def _users(seen: list[dict[str, Any]]) -> list[str]:
    return [m["content"] for m in seen if m["role"] == "user"]


def test_a_steer_joins_the_running_turn_at_the_next_request(tmp_path: Path) -> None:
    heard: list[tuple[str, str]] = []
    requests: list[list[str]] = []
    session: LoopToolSession

    def chat(history: list[dict[str, Any]], _tools: Any) -> ChatStep:
        requests.append(_users(history))
        if len(requests) == 1:
            assert session.steer("No, not that file.")  # arrives while the model works
            return ChatStep("Working.", (("c1", "studio_set_level", {}),))
        return ChatStep("Done, in the other file.")

    session = _loop(tmp_path, chat)
    session.steer_listener = lambda outcome, text: heard.append((outcome, text))
    result = session.run()

    assert result.status == "completed"
    assert requests[0] == ["Start."]
    assert requests[1] == ["Start.", "No, not that file."]  # read with the next request
    assert heard == [(messages.STEER_TAKEN, "No, not that file.")]


def test_a_steer_that_arrives_as_the_model_finishes_is_still_read(tmp_path: Path) -> None:
    heard: list[tuple[str, str]] = []
    requests: list[list[str]] = []
    session: LoopToolSession

    def chat(history: list[dict[str, Any]], _tools: Any) -> ChatStep:
        requests.append(_users(history))
        if len(requests) == 1:
            session.steer("One more thing.")
            return ChatStep("Finished.")  # no tool call: the turn would end here
        return ChatStep("Did that too.")

    session = _loop(tmp_path, chat)
    session.steer_listener = lambda outcome, text: heard.append((outcome, text))
    result = session.run()

    assert result.final_text == "Did that too."
    assert heard == [(messages.STEER_TAKEN, "One more thing.")]


def test_a_steer_after_the_run_is_refused_so_the_window_keeps_it(tmp_path: Path) -> None:
    session = _loop(tmp_path, lambda _h, _t: ChatStep("Done."))
    assert not session.steer("Too early.")  # nothing is running yet
    session.run()
    assert not session.steer("Too late.")


def test_a_steer_stopped_before_it_was_read_comes_back(tmp_path: Path) -> None:
    heard: list[tuple[str, str]] = []
    session: LoopToolSession

    def chat(_history: Any, _tools: Any) -> ChatStep:
        session.steer("Never read.")
        session.cancel()  # Stop, before the next request
        return ChatStep("Working.", (("c1", "studio_set_level", {}),))

    session = _loop(tmp_path, chat)
    session.steer_listener = lambda outcome, text: heard.append((outcome, text))
    assert session.run().status == "cancelled"
    assert heard == [(messages.STEER_RETURNED, "Never read.")]


def test_a_steer_never_answers_a_pending_approval(tmp_path: Path) -> None:
    approver = _Approver(ApprovalChoice.DENY)
    approver.block = True
    calls: list[dict[str, Any]] = []
    steps = iter([
        ChatStep("Working.", (("c1", "studio_set_level", {}),)),
        ChatStep("Stopped there."),
    ])
    session = _loop(tmp_path, lambda _h, _t: next(steps), approver, calls)
    done: list[Any] = []
    worker = threading.Thread(target=lambda: done.append(session.run()), daemon=True)
    worker.start()
    assert approver.waiting.wait(10)  # the approval question is open

    assert session.steer("yes, allow it")  # words that look like an answer

    assert len(approver.asked) == 1 and not done  # still waiting on the person
    assert calls == []  # nothing ran on the strength of a steer
    approver.release.set()  # the person answers: Don't allow
    worker.join(10)
    assert calls == []
    assert done and done[0].status == "completed"


def test_the_queue_is_asked_only_when_a_turn_has_ended(tmp_path: Path) -> None:
    queue = QueuedMessages()
    requests: list[list[str]] = []

    def chat(history: list[dict[str, Any]], _tools: Any) -> ChatStep:
        requests.append(_users(history))
        if len(requests) == 1:
            queue.add("Then the README.")  # queued mid-turn
            assert len(queue) == 1  # and not taken early
        return ChatStep(f"Answer {len(requests)}.")

    session = _loop(tmp_path, chat)
    messages.attach(session, queue, lambda _o, _t: None)
    result = session.run()

    assert requests == [["Start."], ["Start.", "Then the README."]]
    assert result.final_text == "Answer 2." and len(queue) == 0


def test_stop_never_takes_a_queued_message(tmp_path: Path) -> None:
    queue = QueuedMessages()
    queue.add("Still mine.")
    session: LoopToolSession

    def chat(_history: Any, _tools: Any) -> ChatStep:
        session.cancel()
        return ChatStep("Done.")

    session = _loop(tmp_path, chat)
    messages.attach(session, queue, lambda _o, _t: None)
    assert session.run().status == "cancelled"
    assert [i.text for i in queue.items()] == ["Still mine."]


# -- Codex: turn/steer ---------------------------------------------------------------


class _CodexServer:
    """The app server's surface the session uses, scripted."""

    def __init__(self, notify: Any, *, accept: bool = True) -> None:
        self.notify = notify
        self.accept = accept
        self.running = True
        self.steered: list[tuple[str, str, str]] = []
        self.turns: list[str] = []
        self.steer_seen = threading.Event()
        self.finish_first_turn = threading.Event()

    def start(self) -> dict[str, Any]:
        return {}

    def thread_start(self, _params: dict[str, Any]) -> str:
        return "thread-1"

    def read_rate_limits(self, *, timeout: float = 5.0) -> None:
        return None

    def turn_start(self, _thread: str, text: str) -> str:
        self.turns.append(text)
        turn_id = f"turn-{len(self.turns)}"

        def play() -> None:
            if len(self.turns) == 1:
                self.finish_first_turn.wait(10)
            self.notify("turn/completed", {"turn": {"id": turn_id, "status": "completed"}})

        threading.Thread(target=play, daemon=True).start()
        return turn_id

    def turn_steer(self, thread: str, turn: str, text: str, *, timeout: float = 5.0) -> bool:
        self.steered.append((thread, turn, text))
        self.steer_seen.set()
        return self.accept

    def turn_interrupt(self, *_a: Any, **_k: Any) -> bool:
        return True

    def close(self, _timeout: float = 0) -> None:
        self.running = False


def _codex(tmp_path: Path, *, accept: bool = True) -> tuple[CodexToolSession, list[_CodexServer]]:
    servers: list[_CodexServer] = []

    def factory(_folders: Any, _token: str, on_notification: Any, _on_request: Any) -> Any:
        servers.append(_CodexServer(on_notification, accept=accept))
        return servers[-1]

    session = CodexToolSession(
        agent=AgentSpec(id="a", display_name="A", system_prompt=""),
        ctx=AIContext(prompt="Start."),
        tools=_registry(tmp_path, []),
        approver=SimpleNamespace(ask=lambda *_a: ApprovalChoice.DENY),  # type: ignore[arg-type]
        emit=lambda _e: None,
        token_provider=lambda: "token",
        server_factory=factory,
        folders=agent_folders("codex", "a", base=tmp_path / "ai"),
    )
    return session, servers


def _run_until_turn(session: CodexToolSession, servers: list[_CodexServer]) -> Any:
    done: list[Any] = []
    worker = threading.Thread(target=lambda: done.append(session.run()), daemon=True)
    worker.start()
    for _ in range(400):
        if servers and servers[0].turns and session._steerable:  # noqa: SLF001
            break
        threading.Event().wait(0.025)
    return worker, done


def test_codex_steers_the_running_turn_with_turn_steer(tmp_path: Path) -> None:
    session, servers = _codex(tmp_path)
    heard: list[tuple[str, str]] = []
    session.steer_listener = lambda outcome, text: heard.append((outcome, text))
    assert not session.steer("Too early.")  # no turn is running yet
    worker, done = _run_until_turn(session, servers)

    assert session.steer("Use the other branch.")
    assert servers[0].steer_seen.wait(10)
    servers[0].finish_first_turn.set()
    worker.join(10)

    assert servers[0].steered == [("thread-1", "turn-1", "Use the other branch.")]
    assert heard == [(messages.STEER_TAKEN, "Use the other branch.")]
    assert done[0].status == "completed"
    assert servers[0].turns == ["Start."]  # a steer never starts a turn of its own


def test_codex_returns_a_steer_the_engine_refused(tmp_path: Path) -> None:
    session, servers = _codex(tmp_path, accept=False)
    heard: list[tuple[str, str]] = []
    session.steer_listener = lambda outcome, text: heard.append((outcome, text))
    worker, _done = _run_until_turn(session, servers)

    assert session.steer("Too late for this turn.")
    assert servers[0].steer_seen.wait(10)
    servers[0].finish_first_turn.set()
    worker.join(10)

    assert heard == [(messages.STEER_RETURNED, "Too late for this turn.")]


def test_codex_takes_the_next_queued_message_when_the_turn_ends(tmp_path: Path) -> None:
    session, servers = _codex(tmp_path)
    queue = QueuedMessages()
    messages.attach(session, queue, lambda _o, _t: None)
    worker, done = _run_until_turn(session, servers)
    queue.add("Then run the tests.")
    assert len(queue) == 1  # waiting while the turn runs
    servers[0].finish_first_turn.set()
    worker.join(10)

    assert servers[0].turns == ["Start.", "Then run the tests."]
    assert done[0].status == "completed" and len(queue) == 0


# -- Claude: no steering, so the window falls back to the queue ----------------------------


def test_claude_cannot_be_steered_and_takes_the_queue_at_turn_end() -> None:
    from quill.ai_packs.claude_tool_session import ClaudeToolSession

    session = ClaudeToolSession(
        sdk=SimpleNamespace(),
        agent=AgentSpec(id="a", display_name="A", system_prompt=""),
        ctx=AIContext(prompt="Start."),
        registry=SimpleNamespace(),
        approver=SimpleNamespace(),
        emit=lambda _e: None,
    )
    assert not messages.can_steer(session)
    assert not messages.steer(session, "A note.")  # refused: the window queues it
    queue = QueuedMessages()
    queue.add("Next message.")
    messages.attach(session, queue, lambda _o, _t: None)
    assert session._next() == "Next message."  # noqa: SLF001 - the turn-end question
    queue.add("After Stop.")
    session.cancel()
    assert session._next() is None  # noqa: SLF001
    assert len(queue) == 1  # Stop took nothing
