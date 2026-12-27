"""Do a Document Task in QUILL Lite (codex.md 6.2): the handler, called for real.

Every handler is **called** in a lambda: ``quill.tools.lite_command_coverage``
finds coverage by walking the AST for real calls. The agent window is patched
where the shared mixin looks it up, ``quill.ui.agent_window``; QUILL runs the
same handler through its adapter (``test_main_frame_hosted_ai.py``).
"""

from __future__ import annotations

from typing import Any

import pytest

from tests.unit.ui.agent_task_service_fixture import TaskRouteFacts, bind_task_service


class _Window:
    last: dict | None = None

    def __init__(self, parent: Any, hooks: Any, **kwargs: Any) -> None:
        self._hooks = hooks
        type(self).last = {"args": (parent, hooks), "kwargs": kwargs}

    def Show(self):  # noqa: N802 - wx API shape
        pass

    def Raise(self):  # noqa: N802 - wx API shape
        pass

    def SetFocus(self):  # noqa: N802 - wx API shape
        pass

    def Bind(self, *_args: Any, **_kwargs: Any):  # noqa: N802 - wx API shape
        pass


@pytest.fixture
def lite_window(lite_window, monkeypatch):
    from quill.ui.agent_origin_navigation import EditorOrigin
    from quill.ui.document_task_target import replace_lite_document

    # Keep the existing headless control, but model the real live MDI owner.
    # Actual native capture is exercised in test_document_task_target.py.
    # Here only the native isinstance boundary is substituted; the real
    # DocumentTaskTarget checks current owner, generation and control lifetime.
    def capture(cls, owner):
        control = owner._ai_control()
        if owner._ai_parent() is owner and any(child is owner for child in owner.app.frames):
            return cls(owner, control, owner)
        return None

    monkeypatch.setattr(EditorOrigin, "capture", classmethod(capture))

    def make(*args, **kwargs):
        win = lite_window(*args, **kwargs)
        win.app.active_frame = win
        replace_lite_document(win)
        monkeypatch.setattr(win.control, "IsBeingDeleted", lambda: False, raising=False)
        return win

    return make


@pytest.fixture
def agent_window(monkeypatch):
    import quill.ui.agent_window as module

    cls = type("AgentWindow", (_Window,), {"last": None})
    monkeypatch.setattr(module, "AgentWindow", cls)
    return cls


class _Service(TaskRouteFacts):
    signed_in = True
    direct = True

    def __init__(self, connection: str, *, tools: bool) -> None:
        self.connection_in_use = connection
        self.tools = tools
        self.harnesses: list[str] = []

    def can_do(self, capability: str, _connection: str = "") -> bool:
        return capability != "agent_tools" or self.tools

    def request_connection(self, _requires: tuple[str, ...], _on_error: Any) -> str:
        return getattr(self, "request_route", self.connection_in_use)

    def needs_label(self, capability: str) -> str:
        return "" if self.can_do(capability) else "(needs an AI that runs tasks)"

    def agent_harness(self, connection: str) -> object:
        self.harnesses.append(connection)
        return object()

    def capability_offer(self, capability: str) -> Any:
        from quill.core.ai.connection_caps import SwitchOffer

        return SwitchOffer(
            "Agent tasks need a connection that runs tasks. My GitHub Copilot can. "
            "Switch to it and ask?",
            target="copilot",
        )

    def choose(self, connection: str) -> bool:
        self.connection_in_use = connection
        self.tools = True
        return True


def test_on_copilot_the_task_window_opens_on_the_connection_in_use(
    lite_window, agent_window, monkeypatch
):
    win = lite_window("Some text.")
    service = _Service("copilot", tools=True)
    bind_task_service(monkeypatch, win, service)

    (lambda w: w.cmd_ai_task())(win)

    assert service.harnesses == ["copilot"]
    hooks = agent_window.last["args"][1]
    assert hooks.authorization.current()
    assert hooks.connection == "copilot"
    assert win.announcements == []  # the reader says the window; the app says nothing


def test_inactive_or_replaced_document_task_never_opens_a_new_route(
    lite_window, agent_window, monkeypatch
):
    from quill.ui.document_task_target import TARGET_CHANGED, replace_lite_document

    win = lite_window("Original document.")
    service = _Service("copilot", tools=True)
    bind_task_service(monkeypatch, win, service)
    win.app.active_frame = object()
    win.cmd_ai_task()
    assert service.harnesses == [] and agent_window.last is None
    assert win.announcements[-1] == TARGET_CHANGED

    win.app.active_frame = win

    def replaced_during_connection():
        replace_lite_document(win)
        return "copilot", object()

    monkeypatch.setattr(win, "_ai_task_engine", replaced_during_connection)
    win.cmd_ai_task()
    assert agent_window.last is None
    assert win.announcements[-1] == TARGET_CHANGED
    assert win.control.GetValue() == "Original document."


def test_auto_task_uses_the_concrete_route_selected_for_agent_tools(
    lite_window, agent_window, monkeypatch
):
    win = lite_window("Some text.")
    service = _Service("auto", tools=True)
    service.request_route = "own_key"
    bind_task_service(monkeypatch, win, service)

    (lambda w: w.cmd_ai_task())(win)

    assert service.harnesses == ["own_key"]
    hooks = agent_window.last["args"][1]
    assert hooks.connection == "own_key"
    assert hooks.authorization.current()


def test_on_the_free_ai_it_sends_nothing_and_offers_the_switch(
    lite_window, agent_window, monkeypatch
):
    import quill.ui.hosted_ai_connections as connections

    win = lite_window("Some text.")
    service = _Service("free", tools=False)
    bind_task_service(monkeypatch, win, service)
    asked: list[str] = []
    monkeypatch.setattr(
        connections, "ask_yes_no", lambda _p, sentence, default_yes: asked.append(sentence)
    )

    (lambda w: w.cmd_ai_task())(win)

    assert asked and asked[0].startswith("Agent tasks need a connection that runs tasks.")
    assert agent_window.last is None
    assert service.harnesses == []


def test_the_menu_row_says_what_it_needs_on_the_free_ai(lite_window, monkeypatch):
    win = lite_window("Some text.")
    bind_task_service(monkeypatch, win, _Service("free", tools=False))

    label = win._ai_gated_label("cmd_ai_task", "&Do a Document Task...")

    assert label == "&Do a Document Task (needs an AI that runs tasks)..."


def test_a_task_runs_a_lite_command_through_the_parity_table(lite_window, monkeypatch):
    win = lite_window("Some text.")
    ran: list[str] = []
    monkeypatch.setattr(win, "cmd_bold", lambda: ran.append("bold"))

    win._ai_run_command("format.bold")  # COMMAND_EQUIVALENTS: cmd_bold
    assert ran == ["bold"]


def test_safe_mode_says_ai_is_off_and_opens_nothing(lite_window, agent_window, monkeypatch):
    win = lite_window("Some text.")
    monkeypatch.setattr(win, "_ai_safe_mode", lambda: True)

    (lambda w: w.cmd_ai_task())(win)

    assert agent_window.last is None
    assert "Safe Mode" in win.announcements[-1]


def test_propose_alt_text_opens_the_task_with_the_request_filled_in(
    lite_window, agent_window, monkeypatch
):
    """codex.md 6.4: the same window, the alt-text request typed in, nothing sent."""
    from quill.core.ai.doc_images import ALT_TEXT_INSTRUCTION

    win = lite_window("![](a.png)")
    service = _Service("copilot", tools=True)
    bind_task_service(monkeypatch, win, service)

    (lambda w: w.cmd_ai_alt_text())(win)

    hooks = agent_window.last["args"][1]
    assert hooks.authorization.current()
    assert hooks.starter == ALT_TEXT_INSTRUCTION
    assert hooks.title == "Do a Document Task"
    assert win.announcements == []


def test_propose_alt_text_on_the_free_ai_sends_nothing(lite_window, agent_window, monkeypatch):
    import quill.ui.hosted_ai_connections as connections

    win = lite_window("![](a.png)")
    bind_task_service(monkeypatch, win, _Service("free", tools=False))
    monkeypatch.setattr(connections, "ask_yes_no", lambda *_a, **_k: False)

    (lambda w: w.cmd_ai_alt_text())(win)

    assert agent_window.last is None
    label = win._ai_gated_label("cmd_ai_alt_text", "Propose Alt &Text...")
    assert label == "Propose Alt &Text (needs an AI that runs tasks)..."


def test_what_shapes_the_ai_opens_the_read_only_inventory(lite_window, monkeypatch):
    """#2538: QUILL Lite reaches the shared handler; nothing is spoken on open."""
    import quill.ui.ai_shaping_window as module

    made: dict = {}

    class _Frame(_Window):
        def __init__(self, parent: Any, hooks: Any, *, start: str = "") -> None:
            made.update(hooks=hooks, start=start)

    monkeypatch.setattr(module, "ShapingFrame", _Frame)
    win = lite_window("Some text.")
    monkeypatch.setattr(win, "_ai_switched_on", lambda: True)
    monkeypatch.setattr(win, "_open_ai_window", lambda _name, build: build())

    (lambda w: w.cmd_ai_what_shapes())(win)

    from quill.core.ai.shaping_inventory import NO_TASK

    assert made["start"] == ""
    assert [row.sentence for row in made["hooks"].loaded()][0] == NO_TASK
    assert any(row.kind == "memory" for row in made["hooks"].available())
    assert win.announcements == []


def test_answer_waiting_request_and_agent_activity_with_no_task_say_so(lite_window, monkeypatch):
    """#2576: QUILL Lite reaches both shared handlers; with no task each says so once."""
    from quill.core.ai.activity_stream import NOTHING_WAITING
    from quill.ui.agent_insight_commands import NO_TASK_OPEN

    win = lite_window("Some text.")
    monkeypatch.setattr(win, "_ai_safe_mode", lambda: False)

    (lambda w: w.cmd_ai_answer_waiting())(win)
    (lambda w: w.cmd_ai_agent_activity())(win)

    assert win.announcements == [NOTHING_WAITING, NO_TASK_OPEN]


def test_turn_status_with_no_task_says_so(lite_window):
    """#2607: QUILL Lite reaches the shared Turn Status; with no task it says so."""
    from quill.ui.agent_insight_commands import NO_TASK_OPEN

    win = lite_window("Some text.")

    (lambda w: w.cmd_ai_turn_status())(win)

    assert win.announcements == [NO_TASK_OPEN]


def test_on_my_chatgpt_plan_ctrl_3_reaches_quills_own_task_loop(
    lite_window, agent_window, monkeypatch, tmp_path
):
    """My ChatGPT plan runs tasks in QUILL Lite through the shared service, unfaked."""
    from types import SimpleNamespace

    from quill.core.ai.harness.chatgpt_tools import ChatGptToolHarness
    from quill.ui.hosted_ai_service import AiService

    class _Account:
        signed_in = True
        ended_by_openai = False
        model = "gpt-6"
        slug = "quill-lite"

        def access_token(self) -> str:
            return "token"

    win = lite_window("Shopping list. Apples. Bread.")
    app = win._ai_host()
    monkeypatch.setattr(app, "ai_agent_name", "QUILL Lite", raising=False)
    monkeypatch.setattr(app, "data_dir", tmp_path)
    for name, value in {
        "ai_connection": "chatgpt",
        "ai_own_key_model": "",
        "ai_own_key_provider": "openai",
        "ai_copilot_model": "",
        "ai_codex_model": "",
    }.items():
        monkeypatch.setattr(app.settings, name, value, raising=False)
    service = AiService(app)
    service._chatgpt = _Account()
    service.route_announce = lambda _s: None
    bind_task_service(monkeypatch, win, service)
    monkeypatch.setattr(win, "_ai_safe_mode", lambda: False)

    (lambda w: w.cmd_ai_task())(win)

    hooks = agent_window.last["args"][1]
    assert hooks.authorization.current()
    assert hooks.connection == "chatgpt"
    runner = hooks.make_runner(object(), SimpleNamespace(bridge=None))
    assert isinstance(runner.harness, ChatGptToolHarness)
    assert runner.harness.account is service._chatgpt
    assert win.announcements == []
