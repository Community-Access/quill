from types import SimpleNamespace

from quill.core.announce.service import AnnouncementService
from quill.core.lite.settings import Settings as LiteSettings
from quill.core.settings import Settings
from quill.ui import agent_voice_host as native


def test_full_voice_hooks_use_live_settings(monkeypatch):
    settings = Settings()
    host = SimpleNamespace(settings=settings)
    sent = []
    service = AnnouncementService([])
    editor = SimpleNamespace(_ai_host=lambda: host, _announce_service=lambda: service)
    monkeypatch.setattr(native, "save_settings", sent.append)
    hooks = native.voice_hooks_for(editor)
    assert hooks is not None
    assert hooks.settings is settings
    assert hooks.announcements is service
    assert not settings.agent_voice_input_enabled
    hooks.save()
    assert sent == [settings]


def test_lite_voice_hooks_share_existing_save_without_speech():
    settings = LiteSettings()
    saved = []
    braille = []
    host = SimpleNamespace(
        settings=settings,
        save_settings=lambda: saved.append(settings) or True,
        voice=SimpleNamespace(braille=braille.append),
    )
    hooks = native.voice_hooks_for(SimpleNamespace(_ai_host=lambda: host))
    assert hooks is not None
    assert hooks.settings is settings
    assert hooks.app == "lite"
    assert not settings.agent_voice_output_enabled
    hooks.save()
    assert saved == [settings]


def test_opt_in_active_window_delivery_and_pending_cancel(monkeypatch):
    settings = Settings()
    binding = native.AgentVoiceBinding.__new__(native.AgentVoiceBinding)
    binding.closed = False
    binding.hooks = native.AgentVoiceHooks(settings, lambda: None, AnnouncementService([]), "quill")
    binding.window = SimpleNamespace(IsActive=lambda: True)
    sent = []
    cancelled = []
    binding.panel = SimpleNamespace(
        settings=settings,
        capture=SimpleNamespace(active=False),
        readback=SimpleNamespace(stop=lambda: None),
        deliver_reply=lambda text, **kwargs: sent.append((text, kwargs)),
        cancel_listening=lambda **kwargs: cancelled.append(kwargs),
    )
    binding._attach_output_privacy()
    args = dict(engine="codex", fallback_announce=lambda _: None)
    assert not binding.deliver_reply("answer", "fallback", **args)
    settings.agent_voice_output_enabled = True
    monkeypatch.setattr(native, "microphone_holder", lambda: "lite")
    assert not binding.deliver_reply("answer", "fallback", **args)
    monkeypatch.setattr(native, "microphone_holder", lambda: None)
    binding.window.IsActive = lambda: False
    assert not binding.deliver_reply("answer", "fallback", **args)
    binding.window.IsActive = lambda: True
    assert binding.deliver_reply("answer", "fallback", **args)
    assert len(sent) == 1
    binding.pending = lambda: object()
    binding.panel.capture.active = True
    binding.pending_changed()
    assert cancelled == [{"notify": False}]


def test_existing_dictation_cues_only_when_installed_and_not_suppressed(monkeypatch):
    from quill.core.sound_events import SoundEvent

    settings = Settings()
    events = []
    editor = SimpleNamespace(
        _ai_host=lambda: SimpleNamespace(settings=settings),
        _announce_service=lambda: AnnouncementService([]),
        _dictation_cue=events.append,
        _dictation_has_cue=lambda event: event == SoundEvent.WINDOWS_DICTATION_ON,
    )
    hooks = native.voice_hooks_for(editor)
    assert hooks is not None
    hooks.listening_cue(True)
    hooks.listening_cue(False)
    settings.agent_signal_mode = "speech"
    hooks.listening_cue(True)
    assert events == [SoundEvent.WINDOWS_DICTATION_ON]


def test_learning_sound_fallback_uses_real_loaded_task_event():
    from quill.core.ai import agent_cues

    settings = Settings()
    loaded = []
    editor = SimpleNamespace(
        _ai_host=lambda: SimpleNamespace(settings=settings),
        _announce_service=lambda: AnnouncementService([]),
        _dictation_has_cue=lambda event: event in loaded,
    )
    hooks = native.voice_hooks_for(editor)
    assert hooks is not None and not hooks.current_sound_available()
    loaded.append(agent_cues.clip_for(agent_cues.TASK_DONE))
    assert hooks.current_sound_available()
    loaded.clear()
    assert not hooks.current_sound_available()


def test_narrator_never_advances_continuous_turn_and_only_handles_actual_delivery(monkeypatch):
    from quill.core.ai.agent_voice_scope import LOCAL_NARRATOR_ROLE

    settings = Settings()
    settings.agent_voice_output_enabled = True
    binding = native.AgentVoiceBinding.__new__(native.AgentVoiceBinding)
    binding.closed = False
    binding.hooks = native.AgentVoiceHooks(settings, lambda: None, AnnouncementService([]), "quill")
    binding.window = SimpleNamespace(IsActive=lambda: True)
    words, roles, turn_replies = [], [], []
    binding.panel = SimpleNamespace(
        settings=settings,
        capture=SimpleNamespace(active=False),
        readback=SimpleNamespace(stop=lambda: None),
    )
    binding._attach_output_privacy()
    monkeypatch.setattr(native, "microphone_holder", lambda: None)
    args = dict(engine="codex", fallback_announce=words.append, role=LOCAL_NARRATOR_ROLE)

    def refuse(text, **kwargs):
        roles.append(kwargs["role"])
        return False

    binding.panel.deliver_reply = refuse
    assert not binding.deliver_reply("Brief", "Brief", **args)
    assert roles == [LOCAL_NARRATOR_ROLE] and not words

    def fall_back(text, **kwargs):
        kwargs["fallback_announce"]("Brief")
        kwargs["fallback_announce"]("Duplicate")
        return False

    binding.panel.deliver_reply = fall_back
    assert binding.deliver_reply("Brief", "Brief", **args)
    assert words == ["Brief"]
    binding.continuous = SimpleNamespace(
        active=True, reply=lambda text: turn_replies.append(text) or True
    )
    assert not binding.deliver_reply("Brief", "Brief", **args)
    assert not turn_replies
    args.pop("role")
    assert binding.deliver_reply("Agent answer", "Answer", **args)
    assert turn_replies == ["Agent answer"]


def test_native_reply_and_task_outcome_use_real_owner_epoch_and_no_raw_fallback(monkeypatch):
    from quill.core.ai.agent_presenting import Presenting
    from quill.core.announce.message import Channel
    from quill.core.announce.sinks import BaseSink
    from quill.ui.agent_voice_privacy import VOICE_HELD

    class Sink(BaseSink):
        channel = Channel.SPEECH

        def __init__(self):
            super().__init__()
            self.words = []

        def deliver(self, announcement):
            self.words.append(announcement.text)

    sink = Sink()
    service = AnnouncementService([sink])
    settings = Settings(agent_voice_output_enabled=True)
    owner = SimpleNamespace(settings=settings)
    binding = native.AgentVoiceBinding.__new__(native.AgentVoiceBinding)
    binding.closed = False
    binding.hooks = native.AgentVoiceHooks(settings, lambda: None, service, "quill", owner=owner)
    words, fallback, stops = [], [], []
    window = SimpleNamespace(
        IsActive=lambda: True,
        _turn_reply="private answer",
        _hooks=SimpleNamespace(connection="codex"),
        _tell=fallback.append,
    )
    binding.window = window
    binding.panel = SimpleNamespace(
        settings=settings,
        capture=SimpleNamespace(active=False),
        readback=SimpleNamespace(stop=lambda: stops.append("stop")),
        deliver_reply=lambda text, **_: words.append(text) or True,
    )
    binding._attach_output_privacy()
    views = SimpleNamespace(
        window=window, _voice=binding, deliver_local_reply=binding.deliver_reply
    )
    window._views = views
    monkeypatch.setattr(native, "microphone_holder", lambda: None)
    args = dict(engine="codex", fallback_announce=fallback.append, window=window)
    assert native.deliver_native_reply(views, "ordinary answer", "ordinary", **args)
    assert words == ["ordinary answer"]
    service.set_presentation_protection(Presenting(True))
    assert stops
    service.set_presentation_protection(None)
    assert native.deliver_native_reply(views, "private answer", "private summary", **args)
    native.speak_task_outcome(window, SimpleNamespace(error=False), "private summary", False)
    assert words == ["ordinary answer"] and fallback == []
    assert sink.words == [VOICE_HELD]
    from quill.ui.agent_voice_conversation_host import NativeVoiceConversation

    continuous = NativeVoiceConversation(views, binding, send=lambda: False)
    continuous.begin_confirmed(1.2)
    assert not continuous.active
    binding._output_privacy.close()

    window._views = None
    window._presentation_policy = Presenting(True)
    assert native.deliver_native_reply(None, "private answer", "private summary", **args)
    native.speak_task_outcome(window, SimpleNamespace(error=False), "private summary", False)
    assert fallback == []
