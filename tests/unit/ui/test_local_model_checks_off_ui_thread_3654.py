"""Local-model availability is asked off the UI thread (#3654 Ask Quill, #3556 Setup Wizard)."""

from __future__ import annotations

import threading
from types import SimpleNamespace

import pytest

import quill.core.ai.onboarding as ob
from quill.core.ai import local_probe
from quill.ui import ai_readiness
from tests.wx_session import patch_call_after, shared_wx_app

wx = pytest.importorskip("wx")

from quill.ui.ai_setup_wizard import _STEP_CONFIG, _STEP_MODEL, AISetupWizard  # noqa: E402

HOST = "http://10.0.0.9:11434"


class _HeldThreads:
    """Collects background work instead of running it, so a test can decide when."""

    def __init__(self, monkeypatch) -> None:
        self.work: list = []
        held = self.work

        class _Thread:
            def __init__(self, target=None, **_kw) -> None:
                self._target = target

            def start(self) -> None:
                held.append(self._target)

        monkeypatch.setattr(threading, "Thread", _Thread)
        patch_call_after(monkeypatch, lambda fn, *a, **k: fn(*a, **k))

    def run_all(self) -> None:
        pending, self.work[:] = list(self.work), []
        for work in pending:
            work()


# -- Ask Quill (#3654) --------------------------------------------------------- #


def _controller():
    controller = SimpleNamespace(frame=object(), status=[])
    controller._set_status = controller.status.append
    return controller


def test_an_unknown_local_connection_is_checked_in_the_background(monkeypatch) -> None:
    threads = _HeldThreads(monkeypatch)
    asked: list[str] = []
    monkeypatch.setattr(local_probe, "local_probe_host", lambda: HOST)
    monkeypatch.setattr(ob, "ai_connection_ready", lambda: asked.append("probe") or True)
    controller = _controller()
    continued: list[str] = []

    deferred = ai_readiness.defer_until_known(controller, lambda: continued.append("open"))

    assert deferred is True
    assert asked == [] and continued == []  # nothing asked on this (UI) thread
    assert controller.status == [ai_readiness.CHECKING_MESSAGE]

    threads.run_all()

    assert asked == ["probe"]
    assert continued == ["open"]
    # The command runs again and now knows: nothing more is asked.
    assert ai_readiness.defer_until_known(controller, lambda: continued.append("again")) is False
    assert ai_readiness.connection_ready(controller) is True
    assert asked == ["probe"]


def test_a_second_press_while_checking_starts_nothing(monkeypatch) -> None:
    threads = _HeldThreads(monkeypatch)
    monkeypatch.setattr(local_probe, "local_probe_host", lambda: HOST)
    monkeypatch.setattr(ob, "ai_connection_ready", lambda: False)
    controller = _controller()
    continued: list[str] = []

    assert ai_readiness.defer_until_known(controller, lambda: continued.append("first"))
    assert ai_readiness.defer_until_known(controller, lambda: continued.append("second"))

    assert len(threads.work) == 1
    assert controller.status == [ai_readiness.CHECKING_MESSAGE]
    threads.run_all()
    assert continued == ["first"]
    assert ai_readiness.connection_ready(controller) is False


def test_a_keyed_provider_needs_no_check(monkeypatch) -> None:
    threads = _HeldThreads(monkeypatch)
    monkeypatch.setattr(local_probe, "local_probe_host", lambda: "")
    monkeypatch.setattr(ob, "ai_connection_ready", lambda: True)
    controller = _controller()

    assert ai_readiness.defer_until_known(controller, lambda: None) is False
    assert threads.work == [] and controller.status == []
    assert ai_readiness.connection_ready(controller) is True


def test_not_ready_is_asked_again_after_a_short_while(monkeypatch) -> None:
    _HeldThreads(monkeypatch)
    monkeypatch.setattr(local_probe, "local_probe_host", lambda: HOST)
    answers = iter([False, True])
    monkeypatch.setattr(ob, "ai_connection_ready", lambda: next(answers))
    clock = [100.0]
    monkeypatch.setattr(ai_readiness.time, "monotonic", lambda: clock[0])
    controller = _controller()

    assert ai_readiness.connection_ready(controller) is False
    assert ai_readiness.connection_ready(controller) is False  # remembered
    clock[0] += ai_readiness.NOT_READY_SECONDS + 1
    assert ai_readiness.connection_ready(controller) is True  # Ollama was started


def test_a_window_closed_while_checking_does_not_continue(monkeypatch) -> None:
    threads = _HeldThreads(monkeypatch)
    monkeypatch.setattr(local_probe, "local_probe_host", lambda: HOST)
    monkeypatch.setattr(ob, "ai_connection_ready", lambda: True)
    controller = _controller()
    continued: list[str] = []
    ai_readiness.defer_until_known(controller, lambda: continued.append("open"))

    controller.frame = None  # the window went away
    threads.run_all()

    assert continued == []


def test_the_probe_host_is_only_named_for_a_keyless_local_provider(monkeypatch) -> None:
    import quill.core.assistant_ai as assistant_ai
    from quill.core.assistant_ai import AssistantConnectionSettings

    monkeypatch.setattr(
        assistant_ai,
        "load_assistant_connection_settings",
        lambda: AssistantConnectionSettings(provider="ollama", host=HOST),
    )
    assert local_probe.local_probe_host() == HOST

    monkeypatch.setattr(
        assistant_ai,
        "load_assistant_connection_settings",
        lambda: AssistantConnectionSettings(provider="openai"),
    )
    assert local_probe.local_probe_host() == ""


# -- AI Setup Wizard (#3556) --------------------------------------------------- #


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    app.Destroy()


@pytest.fixture
def default_ollama(quill_data_dir, monkeypatch):
    """A never-configured install: the connection defaults to a local Ollama."""
    import quill.core.assistant_ai as assistant_ai
    from quill.core.assistant_ai import AssistantConnectionSettings

    monkeypatch.setattr(ob, "configured_cloud_providers", lambda: [])
    monkeypatch.setattr(ob, "active_cloud_selection", lambda: ("", ""))
    monkeypatch.setattr(
        assistant_ai,
        "load_assistant_connection_settings",
        lambda: AssistantConnectionSettings(),
    )


def test_the_wizard_opens_without_asking_ollama_on_the_ui_thread(
    wx_app, default_ollama, monkeypatch
) -> None:
    threads = _HeldThreads(monkeypatch)
    asked: list[str] = []
    monkeypatch.setattr(
        ob, "ollama_status", lambda host: asked.append(host) or (True, "", "llama3.2")
    )
    frame = wx.Frame(None)
    dlg = AISetupWizard(frame)
    try:
        assert asked == []  # constructed and rendered: nothing asked yet
        assert dlg._added == []

        threads.run_all()

        assert asked == ["http://localhost:11434"]
        assert ("ollama", ob.ONDEVICE_PROVIDER_OPTION.name) in dlg._added
    finally:
        dlg.close()
        frame.Destroy()


def test_a_late_answer_does_not_change_a_list_the_person_is_already_editing(
    wx_app, default_ollama, monkeypatch
) -> None:
    threads = _HeldThreads(monkeypatch)
    monkeypatch.setattr(ob, "ollama_status", lambda host: (True, "", "llama3.2"))
    frame = wx.Frame(None)
    dlg = AISetupWizard(frame)
    try:
        dlg._step = _STEP_CONFIG
        dlg._render()
        threads.run_all()
        assert dlg._added == []
    finally:
        dlg.close()
        frame.Destroy()


def test_an_answer_after_the_wizard_closed_touches_nothing(
    wx_app, default_ollama, monkeypatch
) -> None:
    threads = _HeldThreads(monkeypatch)
    monkeypatch.setattr(ob, "ollama_status", lambda host: (True, "", "llama3.2"))
    frame = wx.Frame(None)
    dlg = AISetupWizard(frame)
    dlg.close()
    frame.Destroy()

    threads.run_all()  # must not raise on the destroyed window

    assert dlg._added == []


def _model_step(dlg) -> None:
    dlg._added = [("ollama", ob.ONDEVICE_PROVIDER_OPTION.name)]
    dlg._provider, dlg._provider_name = "ollama", ob.ONDEVICE_PROVIDER_OPTION.name
    dlg._path = "cloud"
    dlg._step = _STEP_MODEL
    dlg._render()


def test_the_model_step_renders_first_and_fills_the_pull_list_when_it_arrives(
    wx_app, default_ollama, monkeypatch
) -> None:
    threads = _HeldThreads(monkeypatch)
    monkeypatch.setattr(ob, "ollama_status", lambda host: (False, "", ""))
    asked: list[str] = []
    monkeypatch.setattr(ob, "ollama_installed_models", lambda host="": asked.append(host) or [])
    frame = wx.Frame(None)
    dlg = AISetupWizard(frame)
    try:
        threads.run_all()  # the opening check
        _model_step(dlg)

        assert asked == []  # rendered without asking the server
        assert dlg._pull_btn is None
        assert dlg._pull_checking.GetValue() == "Checking Ollama for installed models..."

        threads.run_all()

        assert asked == ["http://localhost:11434"]
        assert dlg._pull_btn is not None and dlg._pull_models
        assert dlg._pull_checking is None
    finally:
        dlg.close()
        frame.Destroy()


def test_coming_back_to_the_model_step_asks_nothing(wx_app, default_ollama, monkeypatch) -> None:
    threads = _HeldThreads(monkeypatch)
    monkeypatch.setattr(ob, "ollama_status", lambda host: (False, "", ""))
    asked: list[str] = []
    monkeypatch.setattr(ob, "ollama_installed_models", lambda host="": asked.append(host) or [])
    frame = wx.Frame(None)
    dlg = AISetupWizard(frame)
    try:
        threads.run_all()
        _model_step(dlg)
        threads.run_all()
        assert len(asked) == 1

        dlg._render()  # a second visit
        dlg._render()  # and a third

        assert len(asked) == 1 and threads.work == []
        assert dlg._pull_btn is not None  # filled at once from what is known
    finally:
        dlg.close()
        frame.Destroy()


def test_an_answer_for_a_step_since_rebuilt_is_not_put_on_screen_twice(
    wx_app, default_ollama, monkeypatch
) -> None:
    threads = _HeldThreads(monkeypatch)
    monkeypatch.setattr(ob, "ollama_status", lambda host: (False, "", ""))
    monkeypatch.setattr(ob, "ollama_installed_models", lambda host="": [])
    frame = wx.Frame(None)
    dlg = AISetupWizard(frame)
    try:
        threads.run_all()
        _model_step(dlg)
        dlg._render()  # rebuilt before the first answer came: two answers pending
        assert len(threads.work) == 2

        threads.run_all()

        choices = [c for c in dlg.dialog.GetChildren() if c.GetName() == "Model to pull"]
        assert len(choices) == 1
    finally:
        dlg.close()
        frame.Destroy()
