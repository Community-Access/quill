"""The earlier speaker pair, retired 2026-12-17 (speaker-finding T11).

pyannote segmentation 3.0 with NVIDIA TitaNet small ran after the words for two
days of test builds and never reached a release. All that is left is a record
Speech Models uses to find a copy and remove it: it is never offered,
downloaded, retried or run.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.windows_dictation import model_store
from quill.core.windows_dictation.model_catalog import CATALOGUE, downloadable
from quill.core.windows_dictation.model_catalog_speakers import (
    EARLIER_SPEAKER_FINDING,
    SPEAKER_FINDING_NEMOTRON,
    SPEAKER_MODELS,
    is_retired,
    is_speaker_model,
    speaker_details,
    speaker_model,
)

OLD = EARLIER_SPEAKER_FINDING


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    return tmp_path


def _put_old_files(whole: bool = True) -> Path:
    folder = model_store.model_folder(OLD)
    folder.mkdir(parents=True)
    for item in OLD.files if whole else OLD.files[:1]:
        (folder / item.name).write_bytes(b"\0" * item.size)
    return folder


def test_nemotron_is_the_only_speaker_download() -> None:
    assert SPEAKER_MODELS == (SPEAKER_FINDING_NEMOTRON,)
    assert speaker_model(OLD.id) is None
    assert speaker_model(OLD.id, retired=True) is OLD
    assert speaker_model(SPEAKER_FINDING_NEMOTRON.id) is SPEAKER_FINDING_NEMOTRON
    assert OLD not in CATALOGUE and downloadable(OLD.id) is None
    assert is_speaker_model(OLD) and is_retired(OLD)
    assert not is_retired(SPEAKER_FINDING_NEMOTRON) and not is_retired(None)


def test_the_record_keeps_the_folder_and_sizes_a_copy_was_saved_with() -> None:
    assert OLD.id == "speaker_finding" and OLD.folder == "speaker-finding"
    assert [item.name for item in OLD.files] == [
        "model.int8.onnx",
        "LICENSE",
        "nemo_en_titanet_small.onnx",
    ]
    assert OLD.download_bytes == 1_540_506 + 1_061 + 40_257_283


def test_it_is_never_downloaded_again(root: Path) -> None:
    def fetch(*_a: object, **_k: object) -> Path:
        pytest.fail("the retired pair must never be fetched")

    with pytest.raises(model_store.ModelDownloadError, match="no longer offered"):
        model_store.download(OLD, fetch=fetch)
    assert not model_store.model_folder(OLD).exists()


def test_a_retry_never_fetches_it(root: Path) -> None:
    from quill.ui.model_download_retry import retry_download

    assert retry_download(None, None, {"model_id": OLD.id}) == ""


def test_remove_deletes_a_whole_or_partial_copy(root: Path) -> None:
    folder = _put_old_files()
    assert model_store.installed(OLD)
    assert OLD not in model_store.installed_models()  # never an engine
    model_store.remove(OLD.id)
    assert not folder.exists()
    folder = _put_old_files(whole=False)
    model_store.remove(OLD.id)
    assert not folder.exists()


def test_the_details_say_it_is_not_used_and_what_remove_frees() -> None:
    text = speaker_details(OLD, "C:/models/speaker-finding", "Downloaded, not used")
    assert text.startswith("These two speaker finding models were used by a test build")
    assert "Find speakers no longer uses them" in text
    assert "Speaker finding (Nemotron)" in text
    assert "Remove deletes them and frees 42 MB." in text
    assert "Status: Downloaded, not used." in text
    assert "Accuracy" not in text and "Download:" not in text
