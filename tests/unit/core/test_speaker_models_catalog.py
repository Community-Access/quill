"""Speaker finding's two models are pinned like every speech model, and kept
out of the speech engine lists."""

from __future__ import annotations

import re

from quill.core.windows_dictation import model_store
from quill.core.windows_dictation.model_catalog import CATALOGUE, downloadable
from quill.core.windows_dictation.model_catalog_speakers import (
    EMBEDDING_FILE,
    SEGMENTATION_FILE,
    SPEAKER_FINDING,
    is_speaker_model,
    speaker_details,
    speaker_model,
)

_SHA = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")


def test_every_file_is_pinned_to_a_repository_commit_size_and_hash() -> None:
    assert [item.role for item in SPEAKER_FINDING.files] == [
        "segmentation",
        "licence",
        "embedding",
    ]
    for item in SPEAKER_FINDING.files:
        assert item.repo and _COMMIT.match(item.commit), item.name
        assert item.size > 0 and _SHA.match(item.sha256), item.name
        url = SPEAKER_FINDING.url(item)
        assert url == f"https://huggingface.co/{item.repo}/resolve/{item.commit}/{item.name}"
        assert "/main/" not in url


def test_the_pins_are_the_ones_verified_on_2026_12_15() -> None:
    assert SEGMENTATION_FILE.repo == "csukuangfj/sherpa-onnx-pyannote-segmentation-3-0"
    assert SEGMENTATION_FILE.commit == "9403a6902bb58e3d5ae8c7e77c3422de279db2e0"
    assert (SEGMENTATION_FILE.name, SEGMENTATION_FILE.size) == ("model.int8.onnx", 1_540_506)
    assert SEGMENTATION_FILE.sha256.startswith("d582f4b4c6b4")
    assert EMBEDDING_FILE.repo == "csukuangfj/speaker-embedding-models"
    assert EMBEDDING_FILE.commit == "7829dca2f727a909e19d85983779c16db91a8f98"
    assert EMBEDDING_FILE.sha256.startswith("ad4a1802485d")
    assert SPEAKER_FINDING.download_bytes == 1_540_506 + 1_061 + 40_257_283


def test_licences_and_sources_are_named() -> None:
    assert "MIT" in SPEAKER_FINDING.licence and "Apache 2.0" in SPEAKER_FINDING.licence
    assert "titanet_small/1.19.0" in SPEAKER_FINDING.licence_url
    assert "NVIDIA/NeMo/blob/v1.19.0/LICENSE" in SPEAKER_FINDING.licence_url
    assert "huggingface.co" in SPEAKER_FINDING.licence_url
    assert SPEAKER_FINDING.source_url.startswith("https://huggingface.co/")


def test_they_are_never_a_speech_engine() -> None:
    assert SPEAKER_FINDING not in CATALOGUE
    assert downloadable(SPEAKER_FINDING.id) is None
    assert speaker_model(SPEAKER_FINDING.id) is SPEAKER_FINDING
    assert speaker_model("parakeet") is None
    assert is_speaker_model(SPEAKER_FINDING) and not is_speaker_model(CATALOGUE[0])


def test_the_model_store_downloads_checks_and_removes_them(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    fetched: list[str] = []

    def fetch(url, final, *, sha256, **_kwargs):
        fetched.append(url)
        size = next(i.size for i in SPEAKER_FINDING.files if url.endswith("/" + i.name))
        final.write_bytes(b"\0" * size)
        return final

    folder = model_store.download(SPEAKER_FINDING, fetch=fetch)
    assert folder == tmp_path / "speaker-finding"
    assert {u.split("/resolve/")[0] for u in fetched} == {
        "https://huggingface.co/csukuangfj/sherpa-onnx-pyannote-segmentation-3-0",
        "https://huggingface.co/csukuangfj/speaker-embedding-models",
    }
    assert model_store.installed(SPEAKER_FINDING)
    assert SPEAKER_FINDING not in model_store.installed_models()  # never an engine
    model_store.remove(SPEAKER_FINDING.id)
    assert not folder.exists()


def test_the_details_say_size_time_accuracy_licence_and_place() -> None:
    text = speaker_details(SPEAKER_FINDING, "C:/models/speaker-finding", "Not downloaded")
    for words in ("42 MB", "minutes for an hour", "Accuracy:", "Licence:", "Saved in:"):
        assert words in text
