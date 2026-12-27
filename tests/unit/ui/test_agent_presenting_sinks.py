"""Real central sink and notifier routes, fake transports only."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from quill.core.ai.task_notify import EVENT_FAILED, EVENT_FINISHED, EVENT_NEEDS_YOU
from quill.core.announce.message import ALL_CHANNELS, Announcement, Channel, Severity

from quill.core.ai.agent_presenting import Presenting
from quill.core.announce.service import AnnouncementService
from quill.ui import agent_window_notices, ai_task_notify

SECRET = "ghp_abcdefghijklmnopqrstuvwxyz1234567890"


class Sink:
    def __init__(self, channel: Channel, action=None):
        self.channel = channel
        self.action = action
        self.values = []

    def can_deliver(self):
        if self.action:
            self.action()
        return True

    def deliver(self, value):
        self.values.append(value)


def test_transition_during_availability_blocks_raw_routine_and_preserves_generic_problem():
    service = AnnouncementService()
    first = Sink(Channel.SPEECH, lambda: service.set_presentation_protection(Presenting(True)))
    later = Sink(Channel.BRAILLE)
    service.add_sink(first)
    service.add_sink(later)
    service.announce(Announcement(text=SECRET))
    assert not first.values and not later.values
    service.set_presentation_protection(None)
    service.announce(Announcement(text=SECRET, severity=Severity.ERROR))
    for sink in (first, later):
        assert len(sink.values) == 1
        assert "important announcement" in sink.values[0].text
        assert SECRET not in repr(sink.values[0])


def test_stale_error_keeps_explicit_channel_restriction_and_protected_alternate_is_not_reused():
    service = AnnouncementService()
    speech = Sink(Channel.SPEECH)
    braille = Sink(Channel.BRAILLE, lambda: service.set_presentation_protection(Presenting(True)))
    service.add_sink(braille)
    service.add_sink(speech)
    service.announce(
        Announcement(text=SECRET, severity=Severity.ERROR, channels=frozenset({Channel.BRAILLE}))
    )
    assert len(braille.values) == 1 and not speech.values
    assert SECRET not in repr(braille.values)
    braille.action = None
    service.announce(Announcement(text="Safe sentence", braille_text="private fragment"))
    assert braille.values[-1].braille == "Safe sentence"
    assert "private fragment" not in repr(braille.values[-1])


def test_explicit_policy_projects_all_sinks_and_does_not_affect_separate_service():
    sinks = [Sink(channel) for channel in ALL_CHANNELS]
    service = AnnouncementService(sinks)
    other_sink = Sink(Channel.SPEECH)
    other = AnnouncementService([other_sink])
    service.set_presentation_protection(Presenting(True))
    service.announce(
        Announcement(
            text=SECRET, braille_text=SECRET[:15], sound_event="routine", context={"x": SECRET}
        )
    )
    for sink in sinks:
        if sink.channel is Channel.SOUND:
            assert not sink.values
        else:
            assert SECRET not in repr(sink.values)
            assert SECRET[:15] not in repr(sink.values)
    other.announce(Announcement(text=SECRET))
    assert other_sink.values[0].text == SECRET
    service.set_presentation_protection(None)
    service.announce(Announcement(text="ordinary"))
    assert any(v.text == "ordinary" for v in sinks[0].values) or any(
        v.text == "ordinary" for sink in sinks for v in sink.values
    )


class Note:
    def __init__(self, title: str, text: str, click: Any):
        self.title, self.text, self.click = title, text, click
        self.closed = False

    def Close(self):
        self.closed = True


def test_actual_notifier_protected_owner_and_stale_activation(monkeypatch, tmp_path):
    state = SimpleNamespace(toasts=[], delayed=[], raised=[], cues=[])
    monkeypatch.setattr(ai_task_notify, "_in_front", lambda: False)
    monkeypatch.setattr(ai_task_notify, "_accepts", lambda: True)
    monkeypatch.setattr(ai_task_notify, "_held_back", lambda _kind: False)
    monkeypatch.setattr(
        ai_task_notify, "_after", lambda fn, *args: state.delayed.append((fn, args))
    )
    monkeypatch.setattr(ai_task_notify, "rise", lambda window: state.raised.append(window) or True)

    def toast(title, body, **kw):
        note = Note(title, body, kw["on_click"])
        state.toasts.append(note)
        return note

    monkeypatch.setattr(ai_task_notify, "_show_toast", toast)

    def make(app):
        host = SimpleNamespace(
            ai_agent_name=app,
            settings=SimpleNamespace(notify_ai_task="every_turn", toasts_enabled=True),
        )
        owner = SimpleNamespace(_ai_host=lambda: host, _ai_parent=lambda: SimpleNamespace())
        notifier = ai_task_notify.TaskNotifier(owner, path=tmp_path / (app + ".json"))
        monkeypatch.setattr(notifier, "_cue", state.cues.append)
        return host, notifier

    host, notifier = make("One")
    _, other = make("Two")
    window = SimpleNamespace()
    assert notifier.tell(EVENT_NEEDS_YOU, SECRET, window=window)
    old = state.toasts[-1]
    old.click()
    window._presentation_policy = Presenting(True)
    assert not notifier.tell(EVENT_FINISHED, SECRET, window=window)
    assert old.closed
    assert notifier.tell(EVENT_FAILED, SECRET, project=True, window=window)
    current = state.toasts[-1]
    assert current.title == "Project task stopped"
    assert current.text == "Task details hidden while presenting"
    assert len(state.cues) == 1
    fn, args = state.delayed.pop()
    fn(*args)  # old toast was closed; never reopens a source window
    assert not state.raised
    current.click()
    fn, args = state.delayed.pop()
    fn(*args)  # protected even for the current toast
    assert not state.raised
    assert current.closed
    assert notifier.open(other.key_for(SimpleNamespace())) is False
    assert other.tell(EVENT_NEEDS_YOU, "Other task")
    assert state.toasts[-1].text == "Other task"
    assert len(state.cues) == 2

    from quill.core.notifications import load_notifications

    records = load_notifications(path=tmp_path / "One.json")
    assert records[-1].body == "Task details hidden while presenting"
    assert records[-1].category == "error"
    host._presentation_policy = Presenting(True)
    window._presentation_policy = Presenting(False)
    assert not notifier.tell(EVENT_FINISHED, SECRET)
    assert notifier.tell(EVENT_FAILED, SECRET)
    assert state.toasts[-1].text == "Task details hidden while presenting"
    assert len(state.cues) == 2


def test_held_task_update_never_replays_old_text_on_protected_return(monkeypatch):
    said = []
    state = SimpleNamespace(front=False)
    monkeypatch.setattr(agent_window_notices, "_app_in_front", lambda: state.front)

    class Window(agent_window_notices.AgentNoticesMixin):
        _hooks = SimpleNamespace(announce=said.append)

    window = Window()
    window._tell(SECRET)
    state.front = True
    window._presentation_policy = Presenting(True)
    window._say_held()
    assert said == ["A task update was held while presenting."]
    state.front = False
    window._tell(SECRET)
    assert SECRET not in window._held_words
    window._presentation_policy = Presenting(False)
    state.front = True
    window._say_held()
    assert said[-1] == "A task update was held while presenting."
    state.front = False
    window._tell(SECRET)
    state.front = True
    # The activation had protection, even though it was disabled before delivery.
    window._say_held(protected_on_return=True)
    assert said[-1] == "A task update was held while presenting."
