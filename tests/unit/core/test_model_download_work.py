"""Speech-model downloads report into the shared progress model."""

from __future__ import annotations

import hashlib
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import model_download_work
from quill.core.model_download_work import download_with_progress
from quill.core.release_assets import DownloadCancelled
from quill.core.work_progress import DONE, FAILED, KIND_MODEL_DOWNLOAD, STOPPED
from quill.core.work_progress_store import WorkStore


def _model(contents: dict[str, bytes]) -> Any:
    files = tuple(
        SimpleNamespace(name=name, size=len(data), sha256=hashlib.sha256(data).hexdigest())
        for name, data in contents.items()
    )
    return SimpleNamespace(
        id="fake-model",
        name="Fake Model",
        folder="fake-model",
        source="Hugging Face",
        files=files,
        download_bytes=sum(item.size for item in files),
        url=lambda item: f"https://example.invalid/{item.name}",
    )


@pytest.fixture
def downloads(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("QUILL_DICTATION_DOWNLOADS", str(tmp_path / "models"))
    return tmp_path


def _fetcher(contents: dict[str, bytes], seen: list[str]) -> Any:
    def fetch(url: str, final: Path, **kwargs: Any) -> Path:
        name = Path(final).name
        seen.append(name)
        kwargs["progress"](0.5, "half")
        kwargs["progress"](1.0, "all here")
        Path(final).write_bytes(contents[name])
        return Path(final)

    return fetch


def test_a_download_reports_files_steps_and_its_end(downloads: Path) -> None:
    contents = {"encoder.onnx": b"e" * 100, "decoder.onnx": b"d" * 300}
    model = _model(contents)
    store = WorkStore(downloads)
    seen: list[str] = []
    started: list[str] = []
    steps: list[str] = []
    real_write = store.write_progress

    def spy(item_id: str, progress: Any, **kwargs: Any) -> bool:
        steps.append(progress.step)
        return real_write(item_id, progress, **kwargs)

    store.write_progress = spy  # type: ignore[method-assign]
    folder = download_with_progress(
        model,
        store,
        fetch=_fetcher(contents, seen),
        on_start=lambda reporter: started.append(reporter.item_id),
    )
    assert seen == ["encoder.onnx", "decoder.onnx"]
    assert (folder / "decoder.onnx").read_bytes() == contents["decoder.onnx"]
    [row] = store.items()
    assert started == [row.id]
    assert row.kind == KIND_MODEL_DOWNLOAD
    assert row.title == "Fake Model"
    assert row.state == DONE
    assert row.progress.bytes_done == 400
    assert row.progress.output_path == str(folder)
    assert row.source_path.endswith("fake-model")
    assert store.extra(row.id) == {"model_id": "fake-model"}
    assert "verifying" in steps  # "Checking the download" was shown


def test_stop_in_the_progress_window_stops_the_download(downloads: Path) -> None:
    contents = {"a.onnx": b"a" * 10}
    model = _model(contents)
    store = WorkStore(downloads)

    def fetch(url: str, final: Path, **kwargs: Any) -> Path:
        [row] = store.items()
        store.request_stop(row.id)
        if kwargs["should_cancel"]():
            raise DownloadCancelled("stopped")
        raise AssertionError("the stop was not seen")

    with pytest.raises(DownloadCancelled):
        download_with_progress(model, store, fetch=fetch)
    [row] = store.items()
    assert row.state == STOPPED
    assert "Retry carries on" in row.message


def test_a_failure_keeps_the_downloader_sentence(downloads: Path) -> None:
    from quill.core.release_assets import ReleaseAssetError

    model = _model({"a.onnx": b"a"})
    store = WorkStore(downloads)

    def fetch(url: str, final: Path, **kwargs: Any) -> Path:
        raise ReleaseAssetError("network down")

    with pytest.raises(Exception):  # noqa: B017 - the model store's own error
        download_with_progress(model, store, fetch=fetch)
    [row] = store.items()
    assert row.state == FAILED
    assert "could not be downloaded" in row.progress.failure
    assert row.progress.advice


def test_the_work_root_follows_the_app(tmp_path: Path) -> None:
    model_download_work.set_work_root(tmp_path, "QUILL Lite")
    try:
        assert model_download_work.work_root() == tmp_path
    finally:
        model_download_work._ROOT.clear()
        model_download_work._APP.clear()


def test_downloading_knows_a_model_already_on_its_way(tmp_path: Path) -> None:
    store = WorkStore(tmp_path)
    assert not model_download_work.downloading("fake-model", store)
    reporter = store.begin(KIND_MODEL_DOWNLOAD, "Fake Model", extra={"model_id": "fake-model"})
    assert model_download_work.downloading("fake-model", store)
    assert not model_download_work.downloading("other-model", store)
    reporter.finish(DONE)
    assert not model_download_work.downloading("fake-model", store)


def test_retry_refuses_what_speech_models_would(monkeypatch: pytest.MonkeyPatch) -> None:
    """S11: already downloading, too little space, or a metered connection."""
    from quill.core import net_metered
    from quill.core.windows_dictation import model_store
    from quill.ui import model_download_retry

    model = SimpleNamespace(id="fake-model", name="Fake Model")
    monkeypatch.setattr(model_download_work, "downloading", lambda model_id: True)
    assert model_download_retry._refusal(model) == "Fake Model is already downloading."
    monkeypatch.setattr(model_download_work, "downloading", lambda model_id: False)
    monkeypatch.setattr(model_store, "free_space_problem", lambda m: "The drive is full.")
    assert model_download_retry._refusal(model) == "The drive is full."
    monkeypatch.setattr(model_store, "free_space_problem", lambda m: "")
    monkeypatch.setattr(net_metered, "connection_cost", lambda: net_metered.METERED)
    assert "metered" in model_download_retry._refusal(model)
    monkeypatch.setattr(net_metered, "connection_cost", lambda: "unmetered")
    assert model_download_retry._refusal(model) == ""
