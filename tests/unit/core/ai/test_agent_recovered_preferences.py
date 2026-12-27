from dataclasses import asdict

import pytest

from quill.core import settings as full_store
from quill.core.ai.agent_looks import LOOK_IDS, initial_look, preset_cards, preview_preset
from quill.core.ai.agent_practice import PRACTICE_DOCUMENT, tutorial_for
from quill.core.ai.agent_preferences import apply_to_editor, options_for, read_local_voices
from quill.core.lite import settings as lite_store
from quill.core.settings_registry import export_portable_settings_with_report


@pytest.mark.parametrize("store", [full_store, lite_store])
def test_shared_actual_defaults_and_save_load(store, tmp_path, monkeypatch):
    live = store.Settings()
    assert not live.agent_voice_input_enabled and not live.agent_voice_output_enabled
    before = asdict(live)
    proposal = preview_preset(
        options_for(live, "classic"),
        "talk_listen",
        supported={"classic", "answer_list"},
        local_voice_input=True,
        local_voice_output=True,
    )
    assert (
        apply_to_editor(
            live,
            "classic",
            proposal,
            {"voice_input"},
            expected_signal_mode="inherit",
            supported={"classic", "answer_list"},
            local_voice_input=True,
            local_voice_output=True,
        )
        == "classic"
    )
    assert live.agent_voice_input_enabled and not live.agent_voice_output_enabled
    assert live.agent_narration == before["agent_narration"]
    live.agent_local_voice_choices = '{"default":{"engine":"sapi5","voice_id":"local-id"}}'
    path = tmp_path / "settings.json"
    if store is full_store:
        monkeypatch.setattr(full_store, "settings_path", lambda: path)
        full_store.save_settings(live)
        actual = full_store.load_settings()
        export, report = export_portable_settings_with_report(actual)
    else:
        lite_store.save(live, path)
        actual = lite_store.load(path)
        export, report = lite_store.export_portable(actual)
    assert actual.agent_voice_input_enabled and not actual.agent_voice_output_enabled
    assert read_local_voices(actual.agent_local_voice_choices)["default"]["voice_id"] == "local-id"
    assert "agent_local_voice_choices" in report.local
    assert "local-id" not in repr(export)


@pytest.mark.parametrize("look", LOOK_IDS)
def test_practice_descriptor_is_deterministic_and_never_real(look):
    tutorial = tutorial_for(look)
    assert tutorial.sample_document == PRACTICE_DOCUMENT
    assert len(tutorial.steps) == 5
    assert tutorial.steps[-2].action == "accept_first"
    assert tutorial.steps[-1].action == "reject_second"


def test_capability_and_existing_defaults():
    caps = {"classic", "answer_list"}
    assert (
        initial_look(
            None,
            existing_user=True,
            chooser_skipped=False,
            screen_reader_active=True,
            supported=caps,
        )
        == "classic"
    )
    assert (
        initial_look(
            None,
            existing_user=False,
            chooser_skipped=True,
            screen_reader_active=True,
            supported=caps,
        )
        == "answer_list"
    )
    rows = preset_cards(caps)
    assert len(rows) == 6
    assert sum(row.enabled for row in rows) == 1
    assert not read_local_voices('{"default":{"engine":"elevenlabs","voice_id":"network"}}')


@pytest.mark.parametrize("store", [full_store, lite_store])
def test_first_run_only_for_absent_profile_survives_restarts(store, tmp_path, monkeypatch):
    path = tmp_path / "settings.json"
    if store is full_store:
        monkeypatch.setattr(store, "settings_path", lambda: path)
        load, save = store.load_settings, store.save_settings
    else:
        load, save = lambda: store.load(path), lambda settings: store.save(settings, path)

    assert not path.exists()
    brand_new = load()
    assert not brand_new.agent_first_run_seen
    assert not path.exists()
    save(brand_new)
    pending = load()
    assert not pending.agent_first_run_seen
    assert not pending.agent_voice_input_enabled and not pending.agent_voice_output_enabled
    pending.agent_first_run_seen = True
    save(pending)
    assert load().agent_first_run_seen
    path.write_text('{"theme":"dark"}', encoding="utf-8")
    assert load().agent_first_run_seen
