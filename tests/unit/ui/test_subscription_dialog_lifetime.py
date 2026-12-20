"""Pure event delivery with a synthetic account. No socket, browser or secret."""

import io
import threading
from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest

from quill.core.ai.chatgpt_loopback import CALLBACK_PATH, LoopbackListener
from quill.ui import hosted_ai_chatgpt as chat
from quill.ui import hosted_ai_connections as choose
from tests.wx_session import patch_call_after


def test_incidental_page_is_not_an_authorization_result(monkeypatch):
    server = Mock()
    monkeypatch.setattr("http.server.ThreadingHTTPServer", server)
    monkeypatch.setattr(threading, "Thread", Mock())
    listener = LoopbackListener()
    handler = server.call_args.args[1]
    page = Mock(wfile=io.BytesIO())
    page.path = CALLBACK_PATH
    handler.do_GET(page)
    assert not listener._done.is_set()
    page.path = CALLBACK_PATH + "?error=access_denied"
    handler.do_GET(page)
    assert listener.wait(0) == {"error": "access_denied"}


def test_browser_fallback_is_still_one_attempt_until_failure(monkeypatch):
    patch_call_after(monkeypatch)
    submitted = []
    monkeypatch.setattr(
        "quill.ui.update_download.thread_submit",
        lambda name, work, **kw: submitted.append((work, kw)),
    )
    account = Mock()
    account.sign_in.side_effect = lambda on_waiting: on_waiting("https://example.invalid/")
    step = Mock()
    step.IsBeingDeleted.return_value = False
    step.open_button.IsEnabled.return_value = True
    step.open_button.Disable.side_effect = lambda: setattr(
        step.open_button.IsEnabled, "return_value", False
    )
    step.open_button.Enable.side_effect = lambda: setattr(
        step.open_button.IsEnabled, "return_value", True
    )
    for method in ("_open", "failed", "waiting"):
        if hasattr(choose.SignInStep, method):
            setattr(step, method, getattr(choose.SignInStep, method).__get__(step))

    def show(frame, title):
        step._on_open = constructor.call_args.args[2]
        step._open()
        work, callbacks = submitted[0]
        work()
        assert "did not open" in step.status.SetValue.call_args.args[0]
        step._open()
        assert len(submitted) == 1
        callbacks["on_failure"]("attempt", RuntimeError("Stopped"))
        step._open()
        assert len(submitted) == 2
        return choose.wx.ID_CANCEL

    constructor = Mock(return_value=step)
    monkeypatch.setattr(choose, "SignInStep", constructor)
    monkeypatch.setattr(choose, "show_modal_dialog", show)
    assert not choose._chatgpt_sign_in(None, account, choose.CHATGPT, "QUILL")
    account.cancel_sign_in.assert_called_once()


def test_subscription_close_detaches_late_results():
    host = Mock()
    host._busy = True
    host._closed = False
    host._account.signed_in = False
    event = Mock()
    chat.ChatGptFrame._on_close(host, event)
    host._account.cancel_sign_in.assert_called_once()
    event.Skip.assert_called_once()
    chat.ChatGptFrame._browser_state(host, "")
    chat.ChatGptFrame._after_sign_in(host)
    chat.ChatGptFrame._sign_in_failed(host, "late")
    host._changed.assert_not_called()
    host._show_signed_in.assert_not_called()
    host._show_signed_out.assert_not_called()
    host._announce.assert_not_called()


@pytest.mark.parametrize("active", [True, False])
def test_unchanged_models_are_not_reset_on_activation(active):
    host = Mock()
    host._hooks.safe_mode = False
    host._service.connection_model.return_value = "selected"
    host._models = {choose.CHATGPT: ([("selected", "Model")], "")}
    row = NS(connection=choose.CHATGPT, state=choose.IN_USE if active else "offline")
    host._disabled_model = choose.ChooseAiFrame._disabled_model.__get__(host)
    host._model.GetStrings.return_value = []
    host._model.Set.side_effect = lambda values: setattr(
        host._model.GetStrings, "return_value", values
    )
    host.refresh.side_effect = lambda: choose.ChooseAiFrame._fill_models(host, row)
    event = Mock()
    event.GetActive.return_value = True
    choose.ChooseAiFrame._on_activate(host, event)
    choose.ChooseAiFrame._on_activate(host, event)
    host._model.Set.assert_called_once()
    if active:
        host._models[choose.CHATGPT] = ([("selected", "Renamed")], "")
        choose.ChooseAiFrame._on_activate(host, event)
        assert host._model.Set.call_count == 2
