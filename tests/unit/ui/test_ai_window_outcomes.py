"""Dialog boundaries only. No service, credentials, subprocess or real saved data."""

import threading
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

import pytest

from quill.ui import ai_library_dialog as library
from quill.ui import assistant_tools as tools
from quill.ui import hosted_ai_saved_chats as chats
from quill.ui import skill_library_dialog as skills
from quill.ui.ai_agent_result_dialog import AIAgentResultDialog
from quill.ui.assistant_panel import AskQuillChatDialog
from quill.ui.hosted_ai_app_ask import show_app_answer
from tests.wx_session import patch_call_after


def test_result_window_owns_the_spoken_answer():
    host = Mock()
    with patch("quill.ui.hosted_ai_pad.AiResultFrame") as result:
        result.return_value.IsShown.return_value = True
        show_app_answer(host, "An answer")
        host._show_ai_window.assert_called_once_with(result.return_value)
        assert result.call_args.kwargs["text"] == "An answer"
        host._announce.assert_not_called()


def test_final_saved_conversation_leaves_a_keyboard_target(monkeypatch):
    host = Mock()
    host._current.return_value = NS(title="Fixture", session_id="test")
    host._rows = []
    monkeypatch.setattr(chats.wx, "MessageDialog", Mock())
    monkeypatch.setattr(chats, "apply_modal_ids", Mock())
    monkeypatch.setattr(chats, "show_modal_dialog", lambda *a: chats.wx.ID_YES)
    monkeypatch.setattr(chats.store, "delete_session", Mock())
    chats.SavedConversationsDialog._on_delete(host)
    host._list.SetFocus.assert_called_once()


def test_rerun_waits_for_destroy_and_focus_return():
    order = []
    host = AIAgentResultDialog.__new__(AIAgentResultDialog)
    host.dialog = Mock()
    prior = NS(SetFocus=lambda: order.append("focus"))
    host._wx = NS(ID_RETRY=3, CallAfter=lambda fn: fn(), Window=NS(FindFocus=lambda: prior))
    host._title = "Fixture"
    host._on_rerun = lambda: order.append("again")
    host.dialog.Destroy.side_effect = lambda: order.append("destroy")

    def modal(*args):
        host._on_rerun_clicked(None)
        order.append("returned")
        return 3

    host._show_modal = modal
    assert host.show() == 3
    assert order == ["returned", "destroy", "focus", "again"]


@pytest.mark.parametrize("kind", ["skill", "prompt", "agent"])
def test_library_reload_follows_selected_id_then_nearest_row(kind):
    page = library._LibraryPage.__new__(library._LibraryPage)
    page._search = Mock()
    page._search.GetValue.return_value = ""
    page._list = Mock()
    page._list.GetSelection.return_value = 1
    page._on_select = Mock()

    def item(key):
        return NS(id=key, kind=kind, name=key, enabled=True, is_builtin=False)

    page._items = [item("a"), item("b")]
    page.set_items([item("c"), item("a"), item("b")])
    page._list.SetSelection.assert_called_with(2)
    page._list.GetSelection.return_value = 2
    page.set_items([item("c"), item("a")])
    page._list.SetSelection.assert_called_with(1)


@pytest.mark.parametrize("unified,cancel_only", [(True, False), (False, False), (True, True)])
def test_close_stops_future_steps_and_suppresses_queued_results(monkeypatch, unified, cancel_only):
    cls = library.AILibraryDialog if unified else skills.SkillLibraryDialog
    host = cls.__new__(cls)
    host.dialog = Mock()
    host.dialog.IsBeingDeleted.return_value = False
    host.dialog.IsModal.return_value = True
    host._cancel = host._cancel_event = threading.Event()
    host._settings = NS(ai_chat_default_provider="fixture", ai_chat_default_model="offline")
    host._run_btn = Mock()
    host._cancel_btn = Mock()
    host._set_status = Mock()
    host._on_skill_done = host._on_done = Mock()
    host._on_skill_cancelled = host._on_cancelled = Mock()
    host._on_error = host._on_run_error = Mock()
    replies = []

    def respond(text):
        replies.append(text)
        if cancel_only:
            host._cancel_run(None)
        else:
            host.close()
        return "first answer"

    host._backend = lambda: NS(respond=respond)
    pending = []
    patch_call_after(monkeypatch, lambda fn, *args: pending.append((fn, args)))
    monkeypatch.setattr(threading, "Thread", lambda target, **kw: NS(start=target))
    monkeypatch.setattr("quill.platform.windows.credential_store.load_secret", lambda *a: "")
    monkeypatch.setattr(
        "quill.core.ai_chat.send_prompt", lambda provider, model, text, **kw: respond(text)
    )

    def run(pack, context, send):
        send("step one")
        send("step two")
        return []

    monkeypatch.setattr("quill.core.skill_pack.run_skill", run)
    monkeypatch.setattr(skills, "run_skill", run, raising=False)
    pack = NS(name="demo", steps=[NS(heading="first"), NS(heading="second")])
    if unified:
        host._start_skill_run(pack, {})
    else:
        host._start_run(pack, {})
    host._set_status.reset_mock()
    for fn, args in pending:
        fn(*args)
    assert replies == ["step one"]
    assert host._cancel.is_set()
    if cancel_only:
        host._on_cancelled.assert_called_once()
        host._on_done.assert_not_called()
        return
    for callback in (host._set_status, host._on_done, host._on_cancelled, host._on_error):
        callback.assert_not_called()


def test_ask_close_stops_thinking_and_drops_late_answer():
    host = AskQuillChatDialog.__new__(AskQuillChatDialog)
    host._thinking_timer = Mock()
    host.dialog = Mock()
    host.dialog.IsBeingDeleted.return_value = False
    host._on_evt_close(None)
    host._thinking_timer.Stop.assert_called_once()
    host._pending_context_note = "untouched"
    host._apply("conversation", "late", "", "")
    assert host._pending_context_note == "untouched"


@pytest.mark.parametrize("which", ["run", "verify_connection", "test_chat"])
def test_assistant_completion_ignores_destroyed_dialog(which):
    cls = tools.RunPythonDialog if which == "run" else tools.AssistantConnectionDialog
    host = cls.__new__(cls)
    host.dialog = NS(IsBeingDeleted=lambda: True)
    if which == "run":
        host._finish_run(NS())
    else:
        getattr(host, "_finish_" + which)(True, "late")


def test_no_result_window_keeps_a_single_spoken_answer():
    host = Mock()
    with patch("quill.ui.hosted_ai_pad.AiResultFrame") as result:
        result.return_value.IsShown.return_value = False
        show_app_answer(host, "An answer")
        host._announce.assert_called_once_with("An answer")
