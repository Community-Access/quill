"""Local recording-model readiness. All files and imports are synthetic."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from quill.core.windows_dictation import engines, model_store
from quill.core.windows_dictation import recording_models as local
from quill.core.windows_dictation.file_models import file_models
from quill.core.windows_dictation.model_catalog import CATALOGUE, downloadable
from tests.recording_models import bundle
from tests.recording_models import speech_files as speech_files


def test_real_bundle_and_language_boundaries(speech_files):
    assert not file_models("en") and not file_models("es")
    bundle(speech_files, "moonshine", "en")
    folder = bundle(speech_files, "whisper", "en")
    assert local.inventory().built_in == {"en": ("whisper", "moonshine"), "es": ()}
    assert not local.present("moonshine", "es")
    bundle(speech_files, "whisper", "es")
    item = folder / engines.model_for("whisper", "en").files[0].name
    item.write_bytes(b"")
    assert local.inventory().built_in == {"en": ("moonshine",), "es": ("whisper",)}
    item.unlink()
    assert [row.id for row in file_models("en")] == ["moonshine"]
    assert [row.id for row in file_models("es")] == ["whisper"]
    assert not local.bundled("unavailable")


def test_empty_profile_recommends_only_compatible_current_models(speech_files):
    found = local.inventory()
    for language in ("en", "es"):
        offer = found.download(language)
        rows = found.catalogue(language)
        assert offer and offer in rows and len(rows) > 1
        assert all(language in row.languages and not row.superseded_by for row in rows)
        assert offer.download_bytes == min(m.download_bytes for m in rows)
    assert found.download("es", "whisper_small").id == "whisper_small"
    assert "es" in found.download("es", "moonshine_base").languages
    assert found.download("unsupported") is None
    assert not model_store.downloads_root().exists()


def test_installed_optional_is_usable_but_never_downloaded_twice(speech_files, monkeypatch):
    for chosen in ("whisper_base", "whisper_medium"):
        model = downloadable(chosen)
        monkeypatch.setattr(model_store, "installed", lambda row, active=model: active == row)
        found = local.inventory()
        assert found.installed == (model,)
        assert model in found.catalogue("es")
        assert found.download("es", chosen) != model
        assert local.present(chosen, "es")


def test_missing_vad_or_native_runtime_requires_repair_before_a_download(tmp_path, monkeypatch):
    from quill.core.windows_dictation import local_recognizer

    monkeypatch.setattr(engines, "model_roots", lambda: [tmp_path])
    bundle(tmp_path, "whisper", "en")
    monkeypatch.setattr(local_recognizer, "_import_sherpa", lambda: pytest.fail("missing VAD"))
    problem = local.inventory()
    assert "voice detector" in problem.problem and "Repair" in problem.problem
    assert not problem.download("en") and not problem.built_in
    (tmp_path / engines.VAD_MODEL.name).write_bytes(b"fixture")

    def fail():
        raise OSError("no native library")

    monkeypatch.setattr(local_recognizer, "_import_sherpa", fail)
    found = local.inventory()
    assert "runtime" in found.problem and "portable" in found.problem
    assert not found.catalogue("en") and not found.installed
    api = SimpleNamespace(
        VoiceActivityDetector=object,
        VadModelConfig=object,
        OfflineRecognizer=SimpleNamespace(from_whisper=object),
    )
    monkeypatch.setattr(local_recognizer, "_import_sherpa", lambda: api)
    found = local.inventory()
    assert not found.problem and found.built_in["en"] == ("whisper",)
    assert all(model.kind == "whisper" for model in found.catalogue("en"))
    assert len(found.catalogue("en")) < len(CATALOGUE)


@pytest.mark.parametrize("portable", [True, False])
def test_recovery_keeps_the_shared_store_location(tmp_path, monkeypatch, portable):
    from quill.core import paths
    from quill.ui.dictation_model_text import confirmation, details_text

    monkeypatch.delenv(model_store.DOWNLOADS_VARIABLE, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(paths, "portable_bundle_root", lambda: tmp_path if portable else None)
    folder = tmp_path / ("data/dictation/models" if portable else "QuillVille/Dictation/models")
    model = downloadable("whisper_base")
    assert model_store.model_folder(model).parent == folder
    for text in (confirmation(model, None), details_text(model, None)):
        assert model.source in text and model.licence_url in text and str(folder) in text
        assert "MB" in text
    assert "never sent anywhere" in confirmation(model, None)
    assert not folder.exists()
