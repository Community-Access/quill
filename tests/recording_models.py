"""A tiny file-layout fixture for the shared recording dialog. No model is loaded."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pytest

from quill.core.windows_dictation import engines, model_store, recording_models
from quill.core.windows_dictation.model_catalog import CATALOGUE


def bundle(root: Path, engine: str, language: str) -> Path:
    info = engines.model_for(engine, language)
    directory = root / info.folder
    directory.mkdir(parents=True, exist_ok=True)
    for item in info.files:
        (directory / item.name).write_bytes(b"synthetic")
    return directory


@pytest.fixture
def speech_files(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "voice-models"
    root.mkdir()
    (root / engines.VAD_MODEL.name).write_bytes(b"synthetic")
    monkeypatch.setattr(engines, "model_roots", lambda: [root])
    monkeypatch.setenv(model_store.DOWNLOADS_VARIABLE, str(tmp_path / "local"))
    supported = frozenset(("whisper", "moonshine", *(row.id for row in CATALOGUE)))
    monkeypatch.setattr(recording_models, "runtime", lambda: ("", supported))
    return root


@pytest.fixture
def bundled_speech(speech_files: Path) -> Path:
    bundle(speech_files, "moonshine", "en")
    bundle(speech_files, "whisper", "en")
    bundle(speech_files, "whisper", "es")
    return speech_files


def wait_for_models(dialog: Any) -> None:
    import wx

    deadline = time.monotonic() + 15
    while (dialog._model_scan_pending or dialog._measuring) and time.monotonic() < deadline:
        wx.Yield()
        time.sleep(0.005)
    assert not dialog._model_scan_pending and not dialog._measuring
