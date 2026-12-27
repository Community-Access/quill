"""Real recap action and model/owner/service, fake dialogs and local WAV only."""

import os
import sys
from types import SimpleNamespace
from wave import open as open_wave

import pytest
import wx

from quill.core.ai import agent_local_readback, agent_local_voice_runtime, agent_voice_reply
from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.conversation_model import ConversationModel, RecordKind, RecordState, Session
from quill.core.announce.service import AnnouncementService
from quill.ui import agent_brief_host, ai_conversation_tools, dialog_contract
from quill.ui.agent_views_host import (
    ReaderDispatch,
    register_live_agent_view,
    unregister_live_agent_view,
)


class Window:
    def IsBeingDeleted(self):
        return False

    def GetParent(self):
        return None


class View:
    def __init__(self):
        self.window = Window()
        self.model = ConversationModel(Session(title="Local task"))
        self.model.start_turn("Review one document")
        self.row = self.model.append(RecordKind.ANSWER, "Reviewed answer")
        self.model.finish("completed")
        self._dispatch = ReaderDispatch(self.model)
        self._closed = False
        self.settings = object()
        self.owner = SimpleNamespace(settings=self.settings)
        self.service = AnnouncementService()
        self.hooks = SimpleNamespace(
            owner=self.owner, settings=self.settings, announcements=self.service
        )
        self._voice = SimpleNamespace(hooks=self.hooks, closed=False)
        self.words = []

    def _announce(self, word):
        self.words.append(word)


@pytest.fixture
def recap(tmp_path, monkeypatch, wx_call_after):
    view = View()
    register_live_agent_view(view)
    actions = agent_brief_host.AgentBriefActions(view, view.hooks)
    workers, completions, reviewed, rendered = [], [], [], []
    target = tmp_path / "private-selected-name.wav"
    state = SimpleNamespace(
        during_review=lambda: None,
        during_chooser=lambda: None,
        during_render=lambda: None,
        choose=wx.ID_OK,
        dispatch_fail=False,
    )

    def review(_window, message):
        reviewed.append(message.text)
        state.during_review()

    class FileDialog:
        def __init__(self, _parent, **_kwargs):
            pass

        def GetPath(self):
            return str(target)

        def Destroy(self):
            pass

    def choose(_dialog, _title):
        state.during_chooser()
        return state.choose

    def render(text, path, *, voice):
        rendered.append((text, voice))
        state.during_render()
        with open_wave(str(path), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(8000)
            out.writeframes(b"\x01\x00" * 10)

    class Worker:
        def __init__(self, *, target, **_kwargs):
            self.target = target

        def start(self):
            workers.append(self.target)

    def queue(callback, *_args, **_kwargs):
        if state.dispatch_fail:
            raise RuntimeError("native dispatcher closed")
        completions.append(callback)

    monkeypatch.setattr(ai_conversation_tools, "read_message_as_text", review)
    monkeypatch.setattr(wx, "FileDialog", FileDialog)
    monkeypatch.setattr(dialog_contract, "show_modal_dialog", choose)
    monkeypatch.setattr(agent_local_voice_runtime, "installed_agent_voices", lambda *_a, **_k: {})
    monkeypatch.setattr(agent_local_readback, "choices_from", lambda _settings: {})
    monkeypatch.setattr(
        agent_voice_reply, "choose_local_voice", lambda *_a, **_k: SimpleNamespace(voice_id="local")
    )
    monkeypatch.setattr(agent_local_voice_runtime, "local_voice_renderer", lambda *_a: render)
    monkeypatch.setattr(agent_brief_host, "Thread", Worker)
    wx_call_after(queue)
    try:
        yield SimpleNamespace(
            view=view,
            actions=actions,
            workers=workers,
            completions=completions,
            reviewed=reviewed,
            rendered=rendered,
            target=target,
            state=state,
        )
    finally:
        actions.close()
        unregister_live_agent_view(view)


def transition(view):
    view.service.set_presentation_protection(Presenting(enabled=True))
    view.service.set_presentation_protection(None)


def test_recapped_exact_review_published_only_in_gui_completion(recap):
    recap.actions.save()
    assert len(recap.reviewed) == len(recap.workers) == 1
    assert not recap.target.exists() and not recap.rendered
    recap.workers.pop()()
    assert recap.rendered == [(recap.reviewed[0], "local")]
    assert not recap.target.exists() and len(recap.completions) == 1
    callback = recap.completions.pop()
    callback()
    assert recap.target.read_bytes().startswith(b"RIFF")
    assert recap.view.words[-1] == "Local audio recap saved."
    callback()  # no stale duplicate publication or announcement
    assert recap.view.words.count("Local audio recap saved.") == 1
    assert list(recap.target.parent.iterdir()) == [recap.target]
    assert not recap.actions._saving


@pytest.mark.parametrize("where", ["review", "chooser", "render", "queued"])
def test_enter_exit_permanently_revokes_exact_save(recap, where):
    if where in ("review", "chooser", "render"):
        setattr(recap.state, "during_" + where, lambda: transition(recap.view))
    recap.actions.save()
    if where in ("review", "chooser"):
        assert not recap.workers and not recap.rendered
    else:
        recap.workers.pop()()
        if where == "queued":
            assert list(recap.target.parent.iterdir())
            transition(recap.view)
            assert not list(recap.target.parent.iterdir())
        recap.completions.pop()()
    assert not recap.target.exists() and not list(recap.target.parent.iterdir())
    assert "Local audio recap saved." not in recap.view.words
    assert not recap.actions._saving


@pytest.mark.parametrize(
    "change",
    ["model_event", "model_reset", "settings", "owner", "service", "close", "registry", "policy"],
)
def test_stale_owner_model_or_view_cannot_publish_queued_stage(recap, change):
    recap.actions.save()
    recap.workers.pop()()
    if change == "model_event":
        recap.view.model.update(recap.view.row.id, state=RecordState.DECLINED)
        recap.view.model.update(recap.view.row.id, state=RecordState.DONE)
    elif change == "model_reset":
        recap.view._dispatch = ReaderDispatch(recap.view.model)
    elif change == "settings":
        recap.view.owner.settings = object()
    elif change == "owner":
        recap.view.hooks.owner = SimpleNamespace(settings=recap.view.settings)
    elif change == "service":
        recap.view.hooks.announcements = AnnouncementService()
    elif change == "close":
        recap.actions.close()
    elif change == "registry":
        unregister_live_agent_view(recap.view)
    elif change == "policy":
        recap.view.owner._presentation_policy = Presenting(enabled=True)
    recap.completions.pop()()
    assert not recap.target.exists() and not list(recap.target.parent.iterdir())
    assert "Local audio recap saved." not in recap.view.words


def test_canceled_picker_or_dispatch_failure_never_creates_recap(recap):
    recap.state.choose = wx.ID_CANCEL
    recap.actions.save()
    assert not recap.workers and not recap.actions._saving
    recap.state.choose = wx.ID_OK
    recap.state.dispatch_fail = True
    recap.actions.save()
    recap.workers.pop()()
    assert not list(recap.target.parent.iterdir()) and not recap.completions
    # A failed dispatcher cannot strand the next explicit save.
    recap.state.dispatch_fail = False
    recap.actions.save()
    recap.workers.pop()()
    recap.completions.pop()()
    assert recap.target.exists()


def test_destination_collision_after_render_keeps_original_file(recap):
    recap.actions.save()
    recap.workers.pop()()
    recap.target.write_bytes(b"Existing")
    recap.completions.pop()()
    assert recap.target.read_bytes() == b"Existing"
    assert list(recap.target.parent.iterdir()) == [recap.target]
    assert recap.view.words[-1] == "The local recap could not be saved. No file was replaced."
    assert all("private-selected-name" not in word for word in recap.view.words)


def test_real_destroy_binding_matches_captured_native_id_not_wrapper_or_child(recap):
    window = recap.view.window
    window.GetId = lambda: 71
    handlers = {}
    window.Bind = lambda event, handler, *_args: handlers.setdefault(event, handler)
    recap.view._view_menu = SimpleNamespace(Append=lambda *_args: object())
    actions = agent_brief_host.install_brief_actions(recap.view, recap.view.hooks)
    try:
        actions.save()
        recap.workers.pop()()
        assert not recap.target.exists() and list(recap.target.parent.iterdir())

        def native_event(identity):
            return SimpleNamespace(GetId=lambda: identity, GetEventObject=object, Skip=lambda: None)

        # A child's propagated notification must not cancel the owner's review.
        handler = handlers[wx.EVT_WINDOW_DESTROY]
        handler(native_event(72))
        assert actions._saving and list(recap.target.parent.iterdir())
        # Real wx can issue a different Python wrapper with the same native ID.
        handler(native_event(71))
        assert not actions._saving
        assert not list(recap.target.parent.iterdir())
        recap.completions.pop()()
        assert not recap.target.exists()
    finally:
        actions.close()


def test_scheduled_native_destruction_refuses_gui_publication_before_destroy_event(
    recap, monkeypatch
):
    recap.actions.save()
    recap.workers.pop()()
    assert not recap.target.exists() and list(recap.target.parent.iterdir())
    # Exercise the real surface_lifetime.window_is_going pending-delete check.
    monkeypatch.setattr(
        wx,
        "GetApp",
        lambda: SimpleNamespace(
            IsScheduledForDestruction=lambda window: window is recap.view.window
        ),
    )
    recap.completions.pop()()
    assert not recap.target.exists() and not list(recap.target.parent.iterdir())
    assert not recap.actions._saving


@pytest.mark.skipif(
    sys.platform != "win32" and not os.environ.get("DISPLAY"), reason="native wx test needs display"
)
@pytest.mark.parametrize("deliver_while_scheduled", [False, True])
def test_actual_menu_action_native_owner_destroy_cancels_stage(
    wx_session_app, recap, deliver_while_scheduled
):
    app = wx.GetApp()
    loop = wx.GUIEventLoop()
    previous = wx.EventLoop.GetActive()
    wx.EventLoop.SetActive(loop)
    frame = wx.Frame(None)
    menu = wx.Menu()
    menu_bar = wx.MenuBar()
    menu_bar.Append(menu, "View")
    frame.SetMenuBar(menu_bar)
    recap.view.window = frame
    recap.view._view_menu = menu
    actions = agent_brief_host.install_brief_actions(recap.view, recap.view.hooks)
    try:
        item = next(
            item for item in menu.GetMenuItems() if "Save this recap" in item.GetItemLabel()
        )
        frame.ProcessWindowEvent(wx.CommandEvent(wx.EVT_MENU.typeId, item.GetId()))
        recap.workers.pop()()
        assert not recap.target.exists() and list(recap.target.parent.iterdir())
        child = wx.Panel(frame)
        child.Destroy()
        app.ProcessPendingEvents()
        loop.ProcessIdle()
        assert actions._saving and list(recap.target.parent.iterdir())

        frame.Destroy()
        # The completion may reach the UI before deferred owner destruction.
        if deliver_while_scheduled:
            recap.completions.pop()()
            assert not recap.target.exists() and not list(recap.target.parent.iterdir())
        # Destroy() schedules actual deletion. Pump the native event loop's
        # idle handler, not a sleep or widened cleanup timeout.
        app.ProcessPendingEvents()
        loop.ProcessIdle()
        assert not actions._saving
        assert not list(recap.target.parent.iterdir())
        if not deliver_while_scheduled:
            recap.completions.pop()()
        assert not recap.target.exists() and not actions._saving
    finally:
        if frame:
            frame.Destroy()
            app.ProcessPendingEvents()
            loop.ProcessIdle()
        wx.EventLoop.SetActive(previous)


def test_only_exact_redacted_review_reaches_the_local_renderer(recap, monkeypatch):
    from quill.stability import redaction

    monkeypatch.setattr(redaction, "_KNOWN_SECRETS", set())
    redaction.remember_secret("Private-Recap-Secret")
    recap.view.model.append(RecordKind.ANSWER, "Local result Private-Recap-Secret.")
    recap.view.model.finish("completed")
    recap.actions.save()
    assert "Private-Recap-Secret" not in recap.reviewed[0]
    recap.workers.pop()()
    assert recap.rendered == [(recap.reviewed[0], "local")]
    recap.completions.pop()()
    assert recap.target.exists()
