"""#3816: closing the sign-in window abandons the device-code poll."""

from __future__ import annotations

import threading
from types import SimpleNamespace

import pytest

import quill.core.ai.device_login as device_login
import quill.ui.hosted_ai_service as service_module
from quill.ui.hosted_ai_service import AiService
from tests.wx_session import patch_call_after, shared_wx_app


class _App:
    ai_agent_name = "QUILL Lite"

    def __init__(self, data_dir) -> None:
        self.data_dir = data_dir
        self.settings = SimpleNamespace(ai_own_key_model="")


@pytest.fixture
def sign_in(tmp_path, monkeypatch):
    """Start a sign-in whose worker is held, so the test runs it by hand."""
    submitted = []
    monkeypatch.setattr(
        service_module,
        "_submit",
        lambda name, work, *, on_success, on_failure: submitted.append((
            name,
            work,
            on_success,
            on_failure,
        )),
    )
    monkeypatch.setattr(service_module, "_call_after", lambda fn, *args: fn(*args))
    monkeypatch.setattr(service_module, "base_url", lambda: "https://ai.example")
    grant = SimpleNamespace(
        user_code="ABCD",
        verification_uri="https://ai.example/go",
        expires_in=600,
        verification_uri_complete="",
        interval=5.0,
    )
    monkeypatch.setattr(device_login, "request_device_code", lambda *_a, **_k: grant)
    saved = []
    monkeypatch.setattr(service_module, "save_token", lambda token: saved.append(token) or True)
    svc = AiService(_App(tmp_path))
    chosen = []
    monkeypatch.setattr(svc, "choose", chosen.append, raising=False)
    said = {"code": [], "done": [], "error": []}
    cancel = svc.start_sign_in(
        on_code=said["code"].append, on_done=said["done"].append, on_error=said["error"].append
    )
    return SimpleNamespace(cancel=cancel, job=submitted[0], said=said, saved=saved, chosen=chosen)


def test_start_sign_in_returns_an_unset_cancel_event(sign_in) -> None:
    assert isinstance(sign_in.cancel, threading.Event)
    assert not sign_in.cancel.is_set()


def test_a_cancel_during_polling_stops_the_poll_and_says_nothing(sign_in, monkeypatch) -> None:
    polls = []

    def poll_once(*_a, **_k):
        polls.append(True)
        sign_in.cancel.set()  # the window closes while the poll is waiting
        return device_login.PollResult(device_login.STATUS_PENDING)

    monkeypatch.setattr(device_login, "poll_once", poll_once)
    name, work, on_success, on_failure = sign_in.job
    try:
        on_success(name, work())
    except Exception as error:  # noqa: BLE001 - stands in for the task manager
        on_failure(name, error)
    assert polls == [True]  # no second poll after the cancel
    assert sign_in.said["error"] == []
    assert sign_in.said["done"] == []
    assert sign_in.saved == []
    assert sign_in.chosen == []


def test_an_authorization_after_the_cancel_connects_nothing(sign_in) -> None:
    sign_in.cancel.set()
    name, _work, on_success, _on_failure = sign_in.job
    result = device_login.PollResult(
        device_login.STATUS_AUTHORIZED, tokens={"access_token": "t", "device_id": "d"}
    )
    on_success(name, result)
    assert sign_in.saved == []
    assert sign_in.chosen == []
    assert sign_in.said["done"] == []


def test_closing_the_sign_in_window_sets_the_cancel(monkeypatch) -> None:
    pytest.importorskip("wx")
    shared_wx_app()
    patch_call_after(monkeypatch, lambda fn, *args: fn(*args))
    from quill.ui.hosted_ai_dialogs import AiSignInFrame

    events = []

    def start_sign_in(**_k):
        events.append(threading.Event())
        return events[-1]

    service = SimpleNamespace(signed_in=False, support_id="", start_sign_in=start_sign_in)
    frame = AiSignInFrame(None, service, lambda _text: None)
    frame._on_show_code(None)  # asking again abandons the first poll
    assert events[0].is_set() and not events[1].is_set()
    frame.Close()
    assert events[1].is_set()
