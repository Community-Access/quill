"""Find speakers' model, Nemotron-3: pinned like every model, its licence kept beside
it, and onnxruntime fetched with it only where the program has none."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from quill.core.windows_dictation import model_store, speakers_nemotron
from quill.core.windows_dictation.model_catalog import CATALOGUE, downloadable
from quill.core.windows_dictation.model_catalog_speakers import (
    EARLIER_SPEAKER_FINDING,
    SPEAKER_FINDING_NEMOTRON,
    SPEAKER_MODELS,
    is_speaker_model,
    speaker_details,
    speaker_model,
)

_SHA = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
MODEL = SPEAKER_FINDING_NEMOTRON


def test_every_file_is_pinned_to_a_commit_size_and_hash() -> None:
    for item in MODEL.files:
        assert _COMMIT.match(item.commit or MODEL.commit), item.name
        assert item.size > 0 and _SHA.match(item.sha256), item.name
        assert "/main/" not in MODEL.url(item)
    names = [item.name for item in MODEL.files]
    assert names == [
        "onnx/model_quantized.onnx",
        "onnx/model_quantized.onnx_data",
        "config.json",
        "README.md",
    ]


def test_the_pins_are_the_ones_verified_on_2026_12_16() -> None:
    assert MODEL.repo == "onnx-community/Nemotron-3-Diarization-ONNX"
    assert MODEL.commit == "353b6f8ad2cac3580e982d7fbdf0a010786b0406"
    weights = MODEL.files[1]
    assert (weights.size, weights.sha256[:12]) == (120_479_872, "002d7483e1c8")
    card = MODEL.files[3]
    assert card.repo == "nvidia/Nemotron-3-Diarization"
    assert MODEL.url(card).startswith("https://huggingface.co/nvidia/Nemotron-3-Diarization/")
    assert 120_000_000 < MODEL.download_bytes < 122_000_000


def test_licence_and_wording() -> None:
    assert "OpenMDW-1.1" in MODEL.licence
    assert "openmdw.ai/license/1-1" in MODEL.licence_url
    assert "121 MB" in MODEL.description
    details = speaker_details(MODEL, "C:/models", "Not downloaded")
    assert "before the words are written" in details
    assert "older" not in MODEL.description  # nothing left to compare it with


def test_it_is_a_speaker_model_never_a_speech_engine() -> None:
    assert SPEAKER_MODELS == (SPEAKER_FINDING_NEMOTRON,)
    assert MODEL not in CATALOGUE
    assert downloadable(MODEL.id) is None
    assert speaker_model(MODEL.id) is MODEL
    assert speaker_model(MODEL.id.upper()) is MODEL
    assert is_speaker_model(MODEL)
    assert speaker_model("moonshine") is None
    assert MODEL.folder != EARLIER_SPEAKER_FINDING.folder


def test_the_bundled_licence_is_the_agreement() -> None:
    text = speakers_nemotron._licence_text()
    assert "OpenMDW License Agreement, version 1.1" in text
    assert "Model Materials" in text
    assert "does not impose any restrictions or obligations" in text


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path))
    return tmp_path


def _fake_fetch(fetched: list[str]) -> Any:
    def fetch(url: str, dest: Path, *, sha256: str, partial: Path, **_kwargs: Any) -> Path:
        name = url.split("/resolve/", 1)[1].split("/", 1)[1]
        item = next(i for i in MODEL.files if i.name == name)
        assert sha256 == item.sha256
        assert partial.parent.is_dir()
        dest.write_bytes(b"\0" * item.size if item.size < 1_000_000 else b"")
        if item.size >= 1_000_000:
            with dest.open("wb") as handle:
                handle.truncate(item.size)
        fetched.append(name)
        return dest

    return fetch


def test_download_makes_the_onnx_folder_and_writes_the_licence(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[str] = []
    real_finish = speakers_nemotron.finish_download

    def finish(model: Any, folder: Path, progress: Any = None, **_kw: Any) -> None:
        calls.append(model.id)
        real_finish(model, folder, progress, runtime_available=lambda: True)

    monkeypatch.setattr(speakers_nemotron, "finish_download", finish)
    fetched: list[str] = []
    folder = model_store.download(MODEL, fetch=_fake_fetch(fetched))
    assert fetched == [item.name for item in MODEL.files]
    assert (folder / "onnx" / "model_quantized.onnx_data").stat().st_size == 120_479_872
    assert model_store.installed(MODEL)
    assert calls == [MODEL.id]
    assert (folder / speakers_nemotron.LICENCE_FILE).is_file()


def test_finish_writes_the_licence_and_skips_onnxruntime_when_present(tmp_path: Path) -> None:
    installs: list[object] = []
    speakers_nemotron.finish_download(
        MODEL,
        tmp_path,
        runtime_available=lambda: True,
        install_runtime=installs.append,
    )
    assert "OpenMDW" in (tmp_path / speakers_nemotron.LICENCE_FILE).read_text(encoding="utf-8")
    assert installs == []


def test_finish_fetches_onnxruntime_when_missing(tmp_path: Path) -> None:
    installs: list[object] = []
    speakers_nemotron.finish_download(
        MODEL, tmp_path, runtime_available=lambda: False, install_runtime=installs.append
    )
    assert len(installs) == 1


def test_a_failed_onnxruntime_fetch_is_a_download_error(tmp_path: Path) -> None:
    from quill.core.speech.onnxruntime_pack import OnnxRuntimeInstallError

    def fail(_progress: object) -> None:
        raise OnnxRuntimeInstallError("Check the internet connection and try again.")

    with pytest.raises(
        model_store.ModelDownloadError, match="onnxruntime, which it needs, did not"
    ):
        speakers_nemotron.finish_download(
            MODEL, tmp_path, runtime_available=lambda: False, install_runtime=fail
        )


def test_finish_does_nothing_for_other_models(tmp_path: Path) -> None:
    speakers_nemotron.finish_download(
        EARLIER_SPEAKER_FINDING,
        tmp_path,
        runtime_available=lambda: False,
        install_runtime=lambda _p: pytest.fail("not for another model"),
    )
    assert not any(tmp_path.iterdir())


def test_ready_needs_files_and_onnxruntime() -> None:
    assert speakers_nemotron.nemotron_ready(lambda: True, lambda: True)
    assert not speakers_nemotron.nemotron_ready(lambda: False, lambda: True)
    assert not speakers_nemotron.nemotron_ready(lambda: True, lambda: False)


def test_remove_knows_the_new_model(root: Path) -> None:
    folder = model_store.model_folder(MODEL)
    (folder / "onnx").mkdir(parents=True)
    (folder / "config.json").write_text("{}", encoding="utf-8")
    model_store.remove(MODEL.id)
    assert not folder.exists()


def test_speech_models_shows_the_earlier_pair_only_where_it_is(root: Path) -> None:
    from quill.ui import dictation_model_text as text

    old = EARLIER_SPEAKER_FINDING
    assert text.speaker_rows() == [MODEL]
    folder = model_store.model_folder(old)
    folder.mkdir(parents=True)
    first = old.files[0]
    (folder / f"{first.name}.part").write_bytes(b"\0" * 10)
    assert text.speaker_rows() == [MODEL, old]
    assert text.status(old) == "Downloaded, not used"
    assert text.row_text(old) == (
        "Earlier speaker finding models: Replaced by Speaker finding (Nemotron). "
        "42 MB. Downloaded, not used."
    )
    model_store.remove(old.id)
    assert text.status(old) == "Removed" and text.speaker_rows() == [MODEL]


def test_onnxruntime_is_named_in_the_consent_only_when_it_comes_too(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.speech import onnxruntime_pack
    from quill.ui import dictation_model_text as text

    monkeypatch.setattr(onnxruntime_pack, "onnxruntime_available", lambda: False)
    asked = text.confirmation(MODEL, None)
    assert "pypi.org" in asked and "MIT licence" in asked and "OpenMDW-1.1" in asked
    assert text.download_bytes(MODEL) > MODEL.download_bytes
    assert "139 MB" in asked or "138 MB" in asked
    monkeypatch.setattr(onnxruntime_pack, "onnxruntime_available", lambda: True)
    assert "pypi.org" not in text.confirmation(MODEL, None)


def test_files_without_onnxruntime_are_not_complete(
    root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.speech import onnxruntime_pack
    from quill.ui import dictation_model_text as text

    monkeypatch.setattr(model_store, "installed", lambda _model: True)
    monkeypatch.setattr(onnxruntime_pack, "onnxruntime_available", lambda: False)
    assert not text.complete(MODEL)
    assert text.status(MODEL).startswith("Partly downloaded")
    monkeypatch.setattr(onnxruntime_pack, "onnxruntime_available", lambda: True)
    assert text.complete(MODEL) and text.status(MODEL) == "Downloaded"


def test_the_finished_sentence_agrees_with_the_name() -> None:
    from quill.core.windows_dictation.model_catalog_speakers import speaker_downloaded

    assert speaker_downloaded(MODEL).startswith("Speaker finding (Nemotron) is downloaded.")


def test_cancel_download_reaches_onnxruntime(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from quill.core.speech import onnxruntime_pack

    seen: list[object] = []
    monkeypatch.setattr(onnxruntime_pack, "onnxruntime_available", lambda: False)
    monkeypatch.setattr(
        onnxruntime_pack,
        "install_onnxruntime",
        lambda _report=None, *, should_cancel=None: seen.append(should_cancel),
    )
    stop = lambda: False  # noqa: E731
    model_store.download(MODEL, fetch=_fake_fetch([]), should_cancel=stop)
    assert seen == [stop]
