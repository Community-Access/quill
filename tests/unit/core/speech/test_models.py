from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.speech import models
from quill.core.speech.provider import InstalledSpeechModel


@pytest.fixture(autouse=True)
def _isolated_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(models, "app_data_dir", lambda: tmp_path)


def _model(model_id: str = "small", provider: str = "whispercpp") -> InstalledSpeechModel:
    return InstalledSpeechModel(
        id=model_id,
        display_name=model_id.title(),
        path=Path("/models") / f"{model_id}.bin",
        size_mb=465,
        provider_id=provider,
        sha256="abc",
        installed_at="2026-06-21T00:00:00Z",
    )


def test_load_empty_when_no_file() -> None:
    assert models.load_installed_models() == []


def test_record_and_load_round_trip() -> None:
    models.record_installed_model(_model())
    loaded = models.load_installed_models()
    assert len(loaded) == 1
    assert loaded[0].id == "small"
    assert loaded[0].path == Path("/models/small.bin")


def test_record_replaces_same_provider_and_id() -> None:
    models.record_installed_model(_model())
    models.record_installed_model(_model())  # same key -> replace, not duplicate
    assert len(models.load_installed_models()) == 1


def test_same_id_different_provider_coexist() -> None:
    models.record_installed_model(_model(provider="whispercpp"))
    models.record_installed_model(_model(provider="faster_whisper"))
    assert len(models.load_installed_models()) == 2


def test_remove_installed_model() -> None:
    models.record_installed_model(_model())
    assert models.remove_installed_model("small", "whispercpp") is True
    assert models.load_installed_models() == []
    assert models.remove_installed_model("small", "whispercpp") is False


def test_malformed_metadata_reads_as_empty(tmp_path: Path) -> None:
    path = models.models_root() / "installed.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{ not json", encoding="utf-8")
    assert models.load_installed_models() == []


def test_a_damaged_row_does_not_hide_the_good_ones() -> None:
    # #4694 row 41: one unreadable size used to raise out of the whole load.
    import json

    path = models.models_root() / "installed.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    good = models._to_dict(_model("base"))
    bad = {**models._to_dict(_model("tiny")), "size_mb": "lots"}
    odd_sha = {**models._to_dict(_model("small")), "sha256": 12}
    path.write_text(
        json.dumps({"schema_version": 1, "models": [bad, good, odd_sha]}), encoding="utf-8"
    )
    loaded = models.load_installed_models()
    assert [m.id for m in loaded] == ["base", "small"]
    assert loaded[1].sha256 is None


def test_two_installs_at_once_both_keep_their_change(monkeypatch: pytest.MonkeyPatch) -> None:
    # #4694 row 41: the read-modify-write had no lock, so the slower writer
    # overwrote the other's row.
    import threading
    import time

    real_load = models.load_installed_models

    def slow_load() -> list[InstalledSpeechModel]:
        found = real_load()
        time.sleep(0.2)  # both writers would read before either writes
        return found

    monkeypatch.setattr(models, "load_installed_models", slow_load)
    threads = [
        threading.Thread(target=models.record_installed_model, args=(_model(name),))
        for name in ("tiny", "base")
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sorted(m.id for m in real_load()) == ["base", "tiny"]
