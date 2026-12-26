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
        capture=SimpleNamespace(active=False),
        deliver_reply=lambda text, **kwargs: sent.append((text, kwargs)),
        cancel_listening=lambda **kwargs: cancelled.append(kwargs),
    )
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
