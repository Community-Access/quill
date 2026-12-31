from types import SimpleNamespace

from quill.core.lite import settings
from quill.core.speech.editor_audio_export import prepare_spoken_text
from quill.core.speech.export_preferences import ExportPreferences, project_dictionary_root
from quill.core.speech.voice_preview_assets import sample_path


def test_preferences_round_trip_and_strip_unrecognized_keys(tmp_path):
    path = tmp_path / "settings.json"
    profile = settings.Settings()
    profile.speech_export_preferences = ExportPreferences.from_dict({
        "engine": "phonon",
        "voice": "default",
        "speed_percent": 130,
        "sentence_pause": 9999,
        "api_key": "do not store",
    }).to_dict()
    settings.save(profile, path)
    saved = settings.load(path).speech_export_preferences
    assert saved["engine"] == "phonon"
    assert saved["speed_percent"] == 130
    assert saved["sentence_pause"] == 2000
    assert "api_key" not in saved


def test_voice_sample_lookup_is_bounded_to_exact_catalog(tmp_path):
    provider = tmp_path / "kokoro"
    provider.mkdir()
    asset = provider / "af_heart.mp3"
    asset.touch()
    assert sample_path("kokoro", "af_heart", [tmp_path]) == asset
    assert sample_path("kokoro", "../outside", [tmp_path]) is None
    assert sample_path("../other", "af_heart", [tmp_path]) is None


def test_shared_pronunciation_and_cleanup(tmp_path, monkeypatch):
    from quill.core.speech import pronunciation as pronunciation

    global_dir = tmp_path / "global"
    global_dir.mkdir()
    monkeypatch.setattr(pronunciation, "global_dir", lambda: global_dir)
    pronunciation.save_dictionary(
        pronunciation.PronunciationDictionary(
            id="names", name="Names", entries=[pronunciation.PronunciationEntry("QUILL", "kwill")]
        )
    )
    family = SimpleNamespace(tts_normalization={}, pronunciation_enabled_dictionary_ids=[])
    assert (
        prepare_spoken_text(
            "QUILL", "sapi5", cleanup=False, pronunciations=True, family_settings=family
        )
        == "kwill"
    )
    assert (
        prepare_spoken_text(
            "QUILL", "sapi5", cleanup=False, pronunciations=False, family_settings=family
        )
        == "QUILL"
    )
    project = tmp_path / "project"
    (project / ".quill" / "pronunciation").mkdir(parents=True)
    assert project_dictionary_root(project / "sub" / "doc.txt") == project
