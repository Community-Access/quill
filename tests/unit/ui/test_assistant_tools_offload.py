"""#3593: AI Hub / AI Connection network calls run on a worker, never in the handler."""

from __future__ import annotations

import threading
from types import SimpleNamespace
from typing import Any

import pytest

import quill.core.assistant_ai as assistant_ai
import quill.ui.assistant_tools as assistant_tools
from quill.ui import off_thread
from quill.ui.assistant_tools import AIHubDialog, AssistantConnectionDialog
from tests.wx_session import patch_call_after


class _Label:
    def __init__(self) -> None:
        self.text = ""

    def SetLabel(self, value: str) -> None:  # noqa: N802
        self.text = value


class _Pool:
    """A task manager whose workers are real threads we can hold and join."""

    def __init__(self) -> None:
        self.threads: list[threading.Thread] = []

    def submit(self, name: str, func: Any, *, on_success: Any = None, on_failure: Any = None):
        def run() -> None:
            try:
                result = func(cancellation_token=None, operation_id=name, progress_callback=None)
            except BaseException as exc:  # noqa: BLE001
                on_failure(name, exc)
                return
            on_success(name, result)

        thread = threading.Thread(target=run)
        self.threads.append(thread)
        thread.start()

    def join(self) -> None:
        for thread in self.threads:
            thread.join(5)


@pytest.fixture
def pool(monkeypatch: pytest.MonkeyPatch) -> _Pool:
    pool = _Pool()
    monkeypatch.setattr(off_thread, "shared_task_manager", lambda: pool)
    patch_call_after(monkeypatch)
    return pool


def _hub(spoken: list[str]) -> AIHubDialog:
    hub = AIHubDialog.__new__(AIHubDialog)
    hub._wx = SimpleNamespace(ICON_INFORMATION=1, ICON_WARNING=2, OK=4)
    hub.dialog = object()
    hub.status = _Label()
    hub._announce = spoken.append
    hub._refresh_summary = lambda verification="": None
    return hub


@pytest.fixture(autouse=True)
def _hub_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        assistant_tools, "load_assistant_connection_settings", lambda: SimpleNamespace(model="")
    )
    monkeypatch.setattr(assistant_tools, "load_assistant_api_key", lambda: "k")
    monkeypatch.setattr(assistant_tools, "dialog_alive", lambda _d: True)


def test_hub_verify_returns_before_the_endpoint_answers(
    monkeypatch: pytest.MonkeyPatch, pool: _Pool
) -> None:
    release = threading.Event()
    seen: dict[str, Any] = {}

    def slow_verify(_settings: object, _key: str) -> tuple[bool, str]:
        seen["thread"] = threading.current_thread()
        release.wait(5)
        return True, "Connection verified."

    boxes: list[str] = []
    monkeypatch.setattr(assistant_tools, "verify_assistant_connection", slow_verify)
    monkeypatch.setattr(
        assistant_tools, "show_message_box", lambda msg, *_a, **_k: boxes.append(msg)
    )
    spoken: list[str] = []
    hub = _hub(spoken)
    hub._on_verify(None)  # returns at once: the fake endpoint is still blocked
    assert hub.status.text == "Verifying the connection..."
    assert spoken == ["Verifying the connection..."] and boxes == []
    release.set()
    pool.join()
    assert seen["thread"] is not threading.main_thread()
    assert boxes == ["Connection verified."] and hub.status.text == "Connection verified."
    assert spoken[-1] == "Connection verified."


def test_hub_verify_failure_is_reported_not_raised(
    monkeypatch: pytest.MonkeyPatch, pool: _Pool
) -> None:
    def boom(_s: object, _k: str) -> tuple[bool, str]:
        raise OSError("host down")

    boxes: list[str] = []
    monkeypatch.setattr(assistant_tools, "verify_assistant_connection", boom)
    monkeypatch.setattr(
        assistant_tools, "show_message_box", lambda msg, *_a, **_k: boxes.append(msg)
    )
    hub = _hub([])
    hub._on_verify(None)
    pool.join()
    assert boxes == ["Could not verify the connection: host down"]


def test_closed_dialog_drops_the_late_result(monkeypatch: pytest.MonkeyPatch, pool: _Pool) -> None:
    monkeypatch.setattr(assistant_tools, "verify_assistant_connection", lambda *_a: (True, "ok"))
    monkeypatch.setattr(assistant_tools, "dialog_alive", lambda _d: False)
    boxes: list[str] = []
    monkeypatch.setattr(
        assistant_tools, "show_message_box", lambda msg, *_a, **_k: boxes.append(msg)
    )
    hub = _hub([])
    hub._on_verify(None)
    pool.join()
    assert boxes == []


def test_hub_list_models_runs_on_a_worker_and_applies_the_pick(
    monkeypatch: pytest.MonkeyPatch, pool: _Pool
) -> None:
    release = threading.Event()

    def slow_list(_settings: object, _key: str) -> tuple[list[str], None]:
        release.wait(5)
        return ["m1", "m2"], None

    monkeypatch.setattr(assistant_ai, "list_assistant_models", slow_list)
    monkeypatch.setattr(
        assistant_tools,
        "SearchableModelPickerDialog",
        lambda _parent, _models: SimpleNamespace(show_modal_and_get_selection=lambda: "m2"),
    )
    saved: list[Any] = []
    monkeypatch.setattr(assistant_tools, "save_assistant_connection_settings", saved.append)
    spoken: list[str] = []
    hub = _hub(spoken)
    hub._on_list_models(None)
    assert hub.status.text == "Listing models..." and saved == []
    release.set()
    pool.join()
    assert hub._settings.model == "m2" and saved == [hub._settings]
    assert spoken[-1] == "Selected model m2"


def _connection() -> AssistantConnectionDialog:
    dlg = AssistantConnectionDialog.__new__(AssistantConnectionDialog)
    dlg._wx = SimpleNamespace(ICON_INFORMATION=1, ICON_WARNING=2, OK=4)
    dlg.dialog = object()
    dlg.connection_status = _Label()
    dlg.api_key = SimpleNamespace(GetValue=lambda: "k")
    dlg._current_settings = lambda: SimpleNamespace(provider="ollama", host="h")
    dlg._model_choices_for_provider = lambda _p: ["base"]
    dlg._set_model_choices = lambda choices, preferred: setattr(
        dlg, "chosen", (list(choices), preferred)
    )
    return dlg


def test_connection_list_models_is_off_thread_and_keeps_every_model(
    monkeypatch: pytest.MonkeyPatch, pool: _Pool
) -> None:
    release = threading.Event()
    where: list[threading.Thread] = []

    def slow_list(_settings: object, _key: str) -> tuple[list[str], None]:
        where.append(threading.current_thread())
        release.wait(5)
        return ["a", "b"], None

    monkeypatch.setattr(assistant_ai, "list_assistant_models", slow_list)
    monkeypatch.setattr(assistant_tools, "missing_required_api_key", lambda *_a: False)
    monkeypatch.setattr(
        assistant_tools,
        "SearchableModelPickerDialog",
        lambda _p, _m: SimpleNamespace(show_modal_and_get_selection=lambda: "b"),
    )
    dlg = _connection()
    dlg._on_list_models(None)
    assert dlg.connection_status.text == "Listing models..."
    release.set()
    pool.join()
    assert where[0] is not threading.main_thread()
    assert dlg.chosen == (["base", "a", "b"], "b")
    assert dlg.connection_status.text == "Selected model: b"


def test_ok_does_not_verify_in_the_handler_and_reports_to_on_verified(
    monkeypatch: pytest.MonkeyPatch, pool: _Pool
) -> None:
    release = threading.Event()
    called_on: list[threading.Thread] = []

    def slow_verify(_s: object, _k: str) -> tuple[bool, str]:
        called_on.append(threading.current_thread())
        release.wait(5)
        return False, "Could not reach the endpoint."

    dlg = _connection()
    dlg.dialog = SimpleNamespace(CentreOnParent=lambda: None, Destroy=lambda: None)
    dlg._wx = SimpleNamespace(ID_OK=5100)
    dlg.vision_default_style = SimpleNamespace(GetSelection=lambda: -1)
    dlg._vision_style_ids = []
    dlg.vision_picker_enabled = SimpleNamespace(GetValue=lambda: True)
    dlg.last_verification_ok = None
    dlg.last_verification_message = ""
    heard: list[tuple[bool, str]] = []
    dlg.on_verified = lambda ok, message: heard.append((ok, message))
    monkeypatch.setattr(assistant_tools, "show_modal_dialog", lambda *_a: 5100)
    monkeypatch.setattr(assistant_tools, "set_active_provider", lambda *_a: None)
    monkeypatch.setattr(assistant_tools, "verify_assistant_connection", slow_verify)
    monkeypatch.setattr("quill.core.live_settings.change_and_save", lambda _f: None)

    assert dlg.show_modal() is True  # returned while the check is still blocked
    assert heard == [] and dlg.last_verification_message == "Checking the connection..."
    release.set()
    pool.join()
    assert called_on[0] is not threading.main_thread()
    assert heard == [(False, "Could not reach the endpoint.")]
    assert dlg.last_verification_ok is False
