"""The optional speech models: every one pinned, CPU only, honest, and in order."""

from __future__ import annotations

import re

import pytest

from quill.core.windows_dictation import engines
from quill.core.windows_dictation.model_catalog import (
    CATALOGUE,
    CPU_ONLY,
    GROUPS,
    catalogue_ids,
    downloadable,
    megabytes,
    offered,
)

_HEX40 = re.compile(r"^[0-9a-f]{40}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


@pytest.mark.parametrize("model", CATALOGUE, ids=lambda m: m.id)
def test_every_model_is_pinned_to_a_commit_a_size_and_a_checksum(model) -> None:
    assert _HEX40.match(model.commit), "a moving ref (main) would change under us"
    assert model.files, "a model with no files"
    for item in model.files:
        assert _HEX64.match(item.sha256), item.name
        assert item.size > 0, item.name
        url = model.url(item)
        assert url.startswith("https://huggingface.co/")
        assert f"/resolve/{model.commit}/" in url
        assert "/main/" not in url
    roles = {item.role for item in model.files}
    if model.kind == "whisper_ct2":  # Whisper with names: one CTranslate2 model file
        assert {"model", "tokens", "vocabulary", "settings"} <= roles
        return
    assert {"encoder", "decoder", "tokens"} <= roles
    if model.kind in {"nemotron", "nemo_transducer"}:
        assert "joiner" in roles


@pytest.mark.parametrize("model", CATALOGUE, ids=lambda m: m.id)
def test_every_model_says_cpu_only_and_names_its_licence_and_sources(model) -> None:
    assert CPU_ONLY in model.description
    assert model.licence and model.licence_url.startswith("https://")
    assert model.source
    assert set(model.languages) <= {"en", "es"} and "en" in model.languages
    assert model.group in GROUPS
    assert model.good_for and model.works_best_on
    # Every accuracy figure names where it was published.
    assert any(site in model.accuracy for site in ("arxiv.org", "huggingface.co", "github.com"))
    assert model.cost_factor > 0


def test_ids_and_folders_are_unique_and_never_a_built_in_engine() -> None:
    ids = catalogue_ids()
    assert len(ids) == len(set(ids))
    assert len({m.folder for m in CATALOGUE}) == len(CATALOGUE)
    assert not set(ids) & {engine.id for engine in engines.ENGINES}


def test_the_vs_code_models_come_first_in_the_owners_order() -> None:
    assert [m.id for m in CATALOGUE[:6]] == [
        "nemotron",
        "parakeet_unified",
        "parakeet",
        "parakeet_ultra",  # v3's successor, in its place (2026-12-15)
        "whisper_small",
        "whisper_base",
    ]
    # Parakeet Unified since 2026-10-22: the fewest mistakes on real speech.
    assert [m.id for m in CATALOGUE if m.suggested] == ["parakeet_unified"]
    groups = [m.group for m in CATALOGUE]
    assert groups == sorted(groups, key=GROUPS.index), "groups stay together, in order"


def test_english_only_whisper_is_english_and_many_languages_includes_spanish() -> None:
    for model in CATALOGUE:
        if model.group == "Whisper, English only":
            assert model.languages == ("en",)
        if model.group == "Whisper, many languages":
            assert "es" in model.languages


def test_a_downloaded_model_is_a_valid_engine_that_punctuates() -> None:
    from quill.core.windows_dictation.preferences import DictationPreferences

    assert engines.coerce_engine("NEMOTRON") == "nemotron"
    assert engines.is_model_engine("whisper_small")
    assert not engines.is_model_engine("windows")
    assert DictationPreferences(engine="parakeet").engine_punctuates
    assert engines.engine_info("nemotron").label.endswith("(downloaded)")


def test_spanish_goes_to_the_model_when_it_knows_spanish_and_to_whisper_when_not() -> None:
    assert engines.model_for("whisper_small", "es").id == "whisper_small"
    assert engines.model_for("moonshine_base", "es").id == "whisper_multilingual"
    assert engines.model_for("nemotron", "en").id == "nemotron"


def test_sizes_read_as_people_expect() -> None:
    assert megabytes(682_215_474) == "682 MB"
    assert megabytes(1_775_753_918) == "1.8 GB"
    assert downloadable("nemotron") is CATALOGUE[0]
    assert downloadable("dragon") is None


def test_parakeet_ultra_is_pinned_to_the_verified_export() -> None:
    # Sizes and SHA-256 from the Hugging Face API tree at this commit
    # (lfs.oid), 2026-12-15; tokens.txt downloaded and hashed (it is v3's).
    ultra = downloadable("parakeet_ultra")
    assert ultra is not None
    assert ultra.repo == "csukuangfj/sherpa-onnx-nemo-parakeet-tdt-0.6b-ultra-int8"
    assert ultra.commit == "402e1190ce85b9793118ee223db21fb0d12f52db"
    assert ultra.kind == "nemo_transducer" and ultra.languages == ("en", "es")
    pins = {item.name: (item.size, item.sha256) for item in ultra.files}
    assert pins == {
        "encoder.int8.onnx": (
            652_282_345,
            "b43072e1b721f18a3df03fcfeb763ff7c4debdf29843598a3aba2f703e2780a3",
        ),
        "decoder.int8.onnx": (
            11_845_274,
            "1fab98fe6c12aded87d2da66272cc9e148d0a0044ce3850a12fe56302ec4a922",
        ),
        "joiner.int8.onnx": (
            6_355_277,
            "8a71aaccfdba3d451775507a889afd2257d2e754463fd81095a8c8f290f924c2",
        ),
        "tokens.txt": (93_939, downloadable("parakeet").files[3].sha256),
    }
    assert ultra.licence.startswith("CC BY 4.0") and "Moondream" in ultra.licence
    assert "NVIDIA" in ultra.licence
    assert not ultra.superseded_by and not ultra.suggested


def test_superseded_models_stay_for_who_has_them_and_leave_new_downloads() -> None:
    superseded = {m.id: m.superseded_by for m in CATALOGUE if m.superseded_by}
    assert superseded == {
        "parakeet": "parakeet_ultra",
        "whisper_medium": "whisper_turbo",
        "whisper_large_v3": "whisper_turbo",
    }
    for model_id, successor in superseded.items():
        model = downloadable(model_id)
        assert downloadable(successor) is not None, successor
        assert not offered(model, installed=False)
        assert offered(model, installed=True)  # it keeps working where it is
        assert engines.is_model_engine(model_id)  # still a valid saved engine
        assert "No longer offered for download" in model.description or (
            "replaces it for new downloads" in model.description
        )
    assert all(offered(m, installed=False) for m in CATALOGUE if not m.superseded_by)
    # v3's pin is left as it was: nobody downloads it anew.
    assert downloadable("parakeet").commit == "2bda32ec70b097a55adaa07d9a7173915b43cc78"


def test_nemotron_names_the_languages_it_is_ready_for_and_large_v3_both_licences() -> None:
    nemotron = downloadable("nemotron")
    # The dictation language list is English and Spanish; the description names
    # the 28 languages (32 locales) NVIDIA rates ready without fine-tuning.
    assert nemotron.languages == ("en", "es")
    assert "28 languages (32 regional variants)" in nemotron.description
    for language in ("French", "Japanese", "Mandarin", "Estonian"):
        assert language in nemotron.description
    assert "Greek" not in nemotron.description  # needs fine-tuning
    large = downloadable("whisper_large_v3").licence
    assert "MIT" in large and "Apache-2.0" in large
    assert downloadable("whisper_turbo").licence == "MIT"
