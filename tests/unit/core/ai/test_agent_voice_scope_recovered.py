from types import SimpleNamespace

import pytest

from quill.core import settings as full
from quill.core.ai.agent_local_readback import choices_from
from quill.core.ai.agent_preferences import read_local_voices
from quill.core.ai.agent_voice_reply import LocalVoice, choose_local_voice
from quill.core.ai.agent_voice_scope import (
    LOCAL_NARRATOR_ROLE,
    VoiceScope,
    set_voice_choice,
    voice_choice,
)
from quill.core.lite import settings as lite
from quill.core.read_aloud import VoiceOption
from quill.ui import agent_voice_controls as native


@pytest.mark.parametrize("store", [full, lite])
def test_scoped_choices_persist_on_actual_both_product_settings(store, tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    if store is full:
        monkeypatch.setattr(store, "settings_path", lambda: path)
        load, save = store.load_settings, store.save_settings
    else:
        load, save = lambda: store.load(path), lambda settings: store.save(settings, path)
    live = store.Settings()
    assert live.agent_voice_silence_tenths == 12
    live.agent_voice_silence_tenths = 37
    default = VoiceScope()
    engine = VoiceScope("by_engine", "codex")
    role = VoiceScope("by_role", "agent")
    narrator = VoiceScope("by_role", LOCAL_NARRATOR_ROLE)
    live.agent_local_voice_choices = set_voice_choice(
        live.agent_local_voice_choices, default, {"engine": "sapi5", "voice_id": "system"}
    )
    live.agent_local_voice_choices = set_voice_choice(
        live.agent_local_voice_choices, engine, {"engine": "phonon", "voice_id": "personal"}
    )
    live.agent_local_voice_choices = set_voice_choice(
        live.agent_local_voice_choices, role, {"engine": "kokoro", "voice_id": "heart"}
    )
    live.agent_local_voice_choices = set_voice_choice(
        live.agent_local_voice_choices, narrator, {"engine": "piper", "voice_id": "reader"}
    )
    save(live)
    loaded = load()
    assert loaded.agent_voice_silence_tenths == 37
    assert not loaded.agent_voice_input_enabled and not loaded.agent_voice_output_enabled
    assert voice_choice(loaded.agent_local_voice_choices, engine)["voice_id"] == "personal"
    local = {
        "sapi5": [VoiceOption("system", "System")],
        "phonon": [VoiceOption("personal", "Personally chosen")],
        "kokoro": [VoiceOption("heart", "Heart")],
        "piper": [VoiceOption("reader", "Local narrator")],
    }
    assert choose_local_voice(
        choices_from(loaded), local, agent_engine="codex", role="agent"
    ) == LocalVoice("kokoro", "heart")
    assert choose_local_voice(
        choices_from(loaded), local, agent_engine="codex", role=LOCAL_NARRATOR_ROLE
    ) == LocalVoice("piper", "reader")
    loaded.agent_local_voice_choices = set_voice_choice(
        loaded.agent_local_voice_choices, narrator, None
    )
    assert choose_local_voice(
        choices_from(loaded), local, agent_engine="codex", role=LOCAL_NARRATOR_ROLE
    ) == LocalVoice("phonon", "personal")
    assert choose_local_voice(
        choices_from(loaded), local, agent_engine="codex", role="agent"
    ) == LocalVoice("kokoro", "heart")
    loaded.agent_local_voice_choices = set_voice_choice(
        loaded.agent_local_voice_choices, role, None
    )
    save(loaded)
    assert choose_local_voice(
        choices_from(load()), local, agent_engine="codex", role="agent"
    ) == LocalVoice("phonon", "personal")
    assert choose_local_voice(choices_from(load()), local, agent_engine="copilot") == LocalVoice(
        "sapi5", "system"
    )
    assert "by_role" not in read_local_voices(load().agent_local_voice_choices)


def test_native_scope_selection_rejects_stale_connection_and_removed_voice(monkeypatch):
    live = full.Settings()
    notes, saved = [], []
    panel = SimpleNamespace(
        _scope=lambda: VoiceScope("by_engine", "codex"),
        current_engine=lambda: "copilot",
        _status=notes.append,
        _find_voices=lambda _: None,
        _voices=[("phonon", "local")],
        voice=SimpleNamespace(GetSelection=lambda: 1),
        settings=live,
        _set_pref=lambda key, value: saved.append((key, value)) or True,
        _render_voice_choices=lambda: None,
    )
    native.AgentVoiceControls._select_voice(panel, None)
    assert not saved and "connection changed" in notes[-1]
    panel.current_engine = lambda: "codex"
    monkeypatch.setattr(native, "installed_agent_voices", lambda settings: {})
    native.AgentVoiceControls._select_voice(panel, None)
    assert not saved and "no longer available" in notes[-1]
    monkeypatch.setattr(
        native,
        "installed_agent_voices",
        lambda settings: {"phonon": [VoiceOption("local", "Local")]},
    )
    native.AgentVoiceControls._select_voice(panel, None)
    assert voice_choice(saved[-1][1], VoiceScope("by_engine", "codex"))["voice_id"] == "local"


def test_actual_scope_chooser_offers_distinct_local_narrator():
    labels, selections, renders = [], [], []
    narrator = VoiceScope("by_role", LOCAL_NARRATOR_ROLE)
    panel = SimpleNamespace(
        _scope=lambda: narrator,
        current_engine=lambda: "codex",
        voice_scope=SimpleNamespace(
            SetItems=lambda items: labels.extend(items),
            SetSelection=selections.append,
        ),
        _render_voice_choices=lambda: renders.append(True),
    )
    native.AgentVoiceControls._update_voice_scopes(panel)
    assert "Brief and recap narrator" in labels
    assert panel._scopes[selections[-1]] == narrator
    assert VoiceScope("by_role", "agent") in panel._scopes
    assert renders == [True]
