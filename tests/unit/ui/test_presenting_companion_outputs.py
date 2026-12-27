"""Actual companion/Lite direct status and shared read-only dialog protection."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.ai.agent_presenting import Presenting
from quill.core.ai.chat_navigation import ChatMessage
from quill.core.announce import AnnouncementService
from quill.core.announce.adapters import VisualSink
from quill.ui import ai_conversation_tools as tools
from quill.ui.conversation_read_privacy import HELD, ReadReviewScope

RAW = "password='private short phrase'"


def test_actual_companion_shell_cache_is_scoped_to_real_service_transition(monkeypatch):
    from quill.ui import announce_wiring, app_shell

    visible, visual = [], []
    bar = SimpleNamespace(SetStatusText=visible.append)
    slot = VisualSink(visual.append)
    service = AnnouncementService([slot])
    monkeypatch.setattr(announce_wiring, "build_announcement_service", lambda _: service)
    cls = app_shell.AppShellFrame
    shell = SimpleNamespace(frame=SimpleNamespace(GetStatusBar=lambda: bar))
    shell._announce_service = lambda: cls._announce_service(shell)
    shell._set_status = lambda text: cls._set_status(shell, text)
    shell._speak_announcement = lambda text, **kw: cls._speak_announcement(shell, text, **kw)
    assert shell._announce_service() is service
    cls._announce(shell, RAW)
    assert shell._status_message == RAW and slot.last_message() == RAW
    service.set_presentation_protection(Presenting(True))
    assert shell._status_message == shell._status_base == slot.last_message() == ""
    assert visible[-1] == ""
    cls._announce(shell, RAW)
    cls._set_status(shell, RAW)
    assert "private short phrase" not in shell._status_message
    assert "private short phrase" not in shell._status_base
    assert "private short phrase" not in visual[-1]
    assert "private short phrase" not in visible[-1]
    service.set_presentation_protection(None)
    assert shell._status_message == shell._status_base == slot.last_message() == ""
    cls._announce(shell, RAW)
    assert shell._status_message == RAW and visible[-1] == RAW


def test_actual_lite_status_speech_and_action_use_only_explicit_window_policy():
    from quill.apps.lite_shell_menu import ShellMenuMixin
    from quill.apps.lite_window import DocumentFrame
    from quill.apps.lite_window_status import DocumentStatusMixin

    spoken, cues = [], []
    voice = SimpleNamespace(speak=lambda text, **_kw: spoken.append(text))
    app = SimpleNamespace(voice=voice, settings=SimpleNamespace(action_feedback="both"))
    window = SimpleNamespace(
        app=app,
        _cue=cues.append,
        _has_sound_for=lambda _: True,
        _document_revision=lambda: 1,
        _arm_message_expiry=lambda: None,
        _touch_status=lambda: None,
    )
    window._set_status_message = lambda message: DocumentStatusMixin._set_status_message(
        window, message
    )
    DocumentFrame._announce(window, RAW)
    assert spoken[-1] == RAW and window._status_message == RAW
    window._presentation_policy = Presenting(True)
    assert (
        DocumentStatusMixin._live_status_message(window) == "Earlier status hidden while presenting"
    )
    DocumentFrame._announce(window, RAW)
    assert "private short phrase" not in spoken[-1]
    assert "private short phrase" not in window._status_message
    DocumentFrame._action(window, "copy", RAW)
    assert not cues
    assert "private short phrase" not in spoken[-1]
    foreign = SimpleNamespace(app=app)
    ShellMenuMixin._announce(foreign, RAW)
    assert spoken[-1] == RAW
    window._presentation_policy = Presenting(False)
    DocumentFrame._action(window, "copy", RAW)
    assert cues == ["copy"] and spoken[-1] == RAW


class Text:
    def __init__(self, value):
        self.value = value

    def ChangeValue(self, value):
        self.value = value

    def SetName(self, value):
        self.name = value


class TextDialog:
    def __init__(self, parent, message):
        self.text = Text(message.text)
        self.message = message
        self.label = SimpleNamespace(SetLabel=lambda value: setattr(self, "label_text", value))
        self.closed = False

    def GetId(self):
        return 12

    def Bind(self, _event, handler):
        self.destroy_handler = handler

    def Unbind(self, _event, *, handler):
        assert handler is self.destroy_handler
        self.destroy_handler = None

    def IsModal(self):
        return True

    def EndModal(self, _code):
        self.closed = True

    def Destroy(self):
        self.closed = True


def test_actual_read_as_text_and_list_hold_unverified_protected_snapshots(monkeypatch):
    service = AnnouncementService()
    ancestor = SimpleNamespace(_announcement_service=service)
    parent = SimpleNamespace(GetParent=lambda: ancestor)
    opened = []
    monkeypatch.setattr(tools, "_MessageTextDialog", TextDialog)
    monkeypatch.setattr(tools, "show_modal_dialog", lambda dialog, _: opened.append(dialog))
    message = ChatMessage(1, 1, "Raw private speaker", RAW)
    service.set_presentation_protection(Presenting(True))
    assert not tools.read_message_as_text(parent, message)
    assert opened[-1].text.value == HELD
    assert opened[-1].message.speaker == "Protected message"
    said = []
    assert tools.show_message_list(parent, [("AI", RAW)], said.append, start=3) == 3
    assert said == [HELD]
    service.set_presentation_protection(None)

    def modal(dialog, _title):
        assert dialog.text.value == RAW
        service.set_presentation_protection(Presenting(True))
        service.set_presentation_protection(None)
        assert dialog.text.value == "" and dialog.closed
        assert dialog.label_text == "Message hidden" and dialog.text.name == "Message hidden"

    monkeypatch.setattr(tools, "show_modal_dialog", modal)
    assert not tools.read_message_as_text(parent, message)

    # Explicit per-parent model protection also refuses a fresh snapshot even
    # without a real transition source. Foreign ordinary scope is unaffected.
    parent._presentation_policy = Presenting(True)
    monkeypatch.setattr(tools, "show_modal_dialog", lambda dialog, _: opened.append(dialog))
    tools.view_message(parent, message)  # protected rendered preview uses safe text
    assert opened[-1].text.value == HELD
    assert tools.read_message_as_text(SimpleNamespace(), message)
    assert opened[-1].text.value == RAW


def test_real_ancestor_epoch_invalidates_only_matching_read_scope():
    first, second = AnnouncementService(), AnnouncementService()
    a = ReadReviewScope(SimpleNamespace(_announcement_service=first))
    b = ReadReviewScope(SimpleNamespace(_announcement_service=second))
    invalidated = []
    a.bind(lambda: invalidated.append("a"))
    b.bind(lambda: invalidated.append("b"))
    first.set_presentation_protection(Presenting(True))
    first.set_presentation_protection(None)
    assert not a.valid and b.valid and invalidated == ["a"]
    b.close()


def test_actual_open_list_cache_and_stale_selection_are_invalidated():
    service = AnnouncementService()
    scope = ReadReviewScope(SimpleNamespace(_announcement_service=service))
    cleared, closed, disabled = [], [], []
    dialog = SimpleNamespace(
        _scope=scope,
        _invalidated=False,
        _messages=[ChatMessage(1, 1, "AI", RAW)],
        position=0,
        list=SimpleNamespace(Clear=lambda: cleared.append(True)),
        _open=SimpleNamespace(Disable=lambda: disabled.append(True)),
        _text=SimpleNamespace(Disable=lambda: disabled.append(True)),
        _first=SimpleNamespace(Disable=lambda: disabled.append(True)),
        IsModal=lambda: True,
        EndModal=lambda _code: closed.append(True),
    )
    dialog._invalidate = lambda: tools.MessageListDialog._invalidate(dialog)
    scope.bind(dialog._invalidate)
    assert tools.MessageListDialog._current(dialog).text == RAW
    service.set_presentation_protection(Presenting(True))
    service.set_presentation_protection(None)
    assert dialog._messages == [] and cleared == closed == [True]
    assert len(disabled) == 3
    assert tools.MessageListDialog._current(dialog) is None
    assert cleared == [True]
