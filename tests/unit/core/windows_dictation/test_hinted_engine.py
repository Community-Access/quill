"""Whisper with names: catalogue, hints, routing and consent (speaker finding T12)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from quill.core.windows_dictation import hinted_engine
from quill.core.windows_dictation.file_queue import TranscriptionJob
from quill.core.windows_dictation.hinted_engine import (
    HINTED_KIND,
    episode_hint,
    finish_download,
    job_hint,
    takes_names,
)
from quill.core.windows_dictation.model_catalog import CATALOGUE, downloadable
from quill.core.windows_dictation.model_catalog_hinted import HINTED_WHISPER

IDS = [model.id for model in HINTED_WHISPER]


def test_the_names_models_are_in_the_catalogue_pinned_and_mit() -> None:
    assert IDS == [
        "whisper_names_base",
        "whisper_names_small",
        "whisper_names_distil",
        "whisper_names_turbo",
    ]
    for model in HINTED_WHISPER:
        assert model in CATALOGUE and model.kind == HINTED_KIND
        assert model.licence == "MIT" and model.group == "Whisper with names"
        assert {item.name for item in model.files} >= {"model.bin", "config.json", "tokenizer.json"}
        assert "MEASURED" not in model.accuracy, "every tier carries its measured result"
    assert downloadable("whisper_names_distil").languages == ("en",)  # type: ignore[union-attr]
    assert not [m for m in HINTED_WHISPER if m.suggested], "optional, never the suggestion"


def test_only_these_models_take_names() -> None:
    assert all(takes_names(model_id) for model_id in IDS)
    for other in ("parakeet_unified", "whisper_turbo", "moonshine", "nemotron", "", "nope"):
        assert not takes_names(other)


def test_the_episode_hint_names_the_show_the_episode_and_its_people() -> None:
    assert (
        episode_hint("Talking Scripture", " Ep 400\nMicah ", ["Mike Day", "Bryce Dunford"])
        == "Talking Scripture. Ep 400 Micah. With Mike Day and Bryce Dunford."
    )
    assert episode_hint("", "", []) == ""
    assert episode_hint("Show", "", ["A", "B", "C"]) == "Show. With A, B and C."


def test_my_words_follow_the_hint_and_other_models_get_none() -> None:
    assert job_hint("whisper_names_small", "Show.", ["NVDA", "wxPython"]) == "Show. NVDA, wxPython."
    assert job_hint("whisper_names_small", "", ["NVDA"]) == "NVDA."
    assert job_hint("parakeet_unified", "Show.", ["NVDA"]) == ""
    assert len(job_hint("whisper_names_base", "x" * 900)) <= 400


def test_the_hint_survives_the_queue(tmp_path: Path) -> None:
    job = TranscriptionJob(
        app="QUILL Cast",
        source_path=str(tmp_path / "a.mp3"),
        model="whisper_names_turbo",
        hint="Talking  Scripture.\nMicah.",
    )
    again = TranscriptionJob.from_mapping(job.to_mapping())
    assert again is not None and again.hint == "Talking Scripture. Micah."
    assert again.file_job().hint == "Talking Scripture. Micah."
    old = job.to_mapping()
    del old["hint"]
    assert TranscriptionJob.from_mapping(old).hint == ""  # type: ignore[union-attr]


def test_a_names_job_runs_the_hinted_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.windows_dictation import file_transcribe

    seen: dict[str, Any] = {}

    def recogniser(model: Any, language: str, hint: str, *, task: str) -> str:
        seen.update(model=model.id, language=language, hint=hint, task=task)
        return "recogniser"

    monkeypatch.setattr(hinted_engine, "hinted_recogniser", recogniser)
    job = file_transcribe.FileJob(path="a.wav", model="whisper_names_small", hint="Micah.")
    assert file_transcribe._real_engine(job)[0] == "recogniser"
    assert seen == {
        "model": "whisper_names_small",
        "language": job.language,
        "hint": "Micah.",
        "task": "transcribe",
    }


def test_prompt_less_engines_never_see_the_hint() -> None:
    from quill.core.speech.providers.sherpa_shared import PROMPT_UNSUPPORTED

    assert PROMPT_UNSUPPORTED  # the warning the prompt-less engines still give
    assert job_hint("moonshine", "Micah.", ["Nahum"]) == ""


def test_dictation_never_offers_a_names_model(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.windows_dictation import engines, model_store

    monkeypatch.setattr(model_store, "installed_models", lambda: list(HINTED_WHISPER))
    assert not [row for row in engines.engine_choices() if "names" in str(row)]


def test_a_download_adds_ctranslate2_only_where_it_is_missing(tmp_path: Path) -> None:
    model = downloadable("whisper_names_base")
    calls: list[Any] = []
    finish_download(model, tmp_path, runtime_available=lambda: True, install_runtime=calls.append)
    assert calls == []
    finish_download(
        model, tmp_path, "progress", runtime_available=lambda: False, install_runtime=calls.append
    )
    assert calls == ["progress"]
    finish_download(
        downloadable("parakeet_unified"),
        tmp_path,
        runtime_available=lambda: False,
        install_runtime=calls.append,
    )
    assert calls == ["progress"]


def test_a_failed_ctranslate2_says_the_files_arrived(tmp_path: Path) -> None:
    from quill.core.speech.ctranslate2_pack import CTranslate2InstallError
    from quill.core.windows_dictation.model_store import ModelDownloadError

    def fail(_progress: Any) -> None:
        raise CTranslate2InstallError("Check your internet connection and try again.")

    with pytest.raises(ModelDownloadError, match="downloaded, but ctranslate2"):
        finish_download(
            downloadable("whisper_names_small"),
            tmp_path,
            runtime_available=lambda: False,
            install_runtime=fail,
        )


def test_consent_names_the_library_its_source_size_and_licence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.speech import ctranslate2_pack
    from quill.ui import dictation_model_text as text

    model = downloadable("whisper_names_turbo")
    assert text.runtime_name(model) == "ctranslate2"
    monkeypatch.setattr(ctranslate2_pack, "ctranslate2_available", lambda: False)
    asked = text.confirmation(model, None)
    assert "ctranslate2" in asked and "PyPI" in asked and "MIT" in asked
    assert "deepdml" in asked and "MB" in asked
    assert text.download_bytes(model) > model.download_bytes
    monkeypatch.setattr(ctranslate2_pack, "ctranslate2_available", lambda: True)
    assert "ctranslate2" not in text.confirmation(model, None)
    assert text.runtime_name(downloadable("parakeet_unified")) == ""


def test_a_missing_runtime_is_one_sentence(monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.speech import ctranslate2_pack
    from quill.core.windows_dictation import model_store
    from quill.core.windows_dictation.file_transcribe import FileTranscribeError

    model = downloadable("whisper_names_small")
    monkeypatch.setattr(model_store, "installed", lambda _m: False)
    with pytest.raises(FileTranscribeError, match="is not downloaded"):
        hinted_engine.hinted_recogniser(model, "en", "")
    monkeypatch.setattr(model_store, "installed", lambda _m: True)
    monkeypatch.setattr(ctranslate2_pack, "ctranslate2_available", lambda: False)
    with pytest.raises(FileTranscribeError, match="needs ctranslate2"):
        hinted_engine.hinted_recogniser(model, "en", "")
