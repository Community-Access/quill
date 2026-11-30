"""QUILL Lite's settings writer survives a non-OSError and keeps saving (#3161)."""

from __future__ import annotations

import copy
from types import SimpleNamespace

import pytest

from quill.apps import lite_settings_persistence as persistence
from quill.core.lite import settings as settings_mod
from tests.wx_session import patch_call_after


class _App(persistence.LiteSettingsPersistenceMixin):
    shutting_down = False

    def __init__(self) -> None:
        self.frames: list = []
        self.voice = SimpleNamespace(speak=lambda *_a, **_k: None)
        self._stop_write_reports = lambda: None
        self.settings = settings_mod.load()
        self._settings_baseline = copy.deepcopy(self.settings)


@pytest.fixture(autouse=True)
def _isolated(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    patch_call_after(monkeypatch, persistence)


def test_value_error_does_not_wedge_the_writer(monkeypatch: pytest.MonkeyPatch) -> None:
    app = _App()
    real_save = settings_mod.save
    calls = {"n": 0}

    def flaky(value):
        calls["n"] += 1
        if calls["n"] == 1:
            raise ValueError("not serialisable")
        return real_save(value)

    monkeypatch.setattr(settings_mod, "save", flaky)
    app.settings.word_wrap = not app.settings.word_wrap
    app._queue_settings_save()
    app.flush_settings_writes()  # must not re-raise
    assert app.settings_dirty is True

    # A later change is submitted to a worker and reaches the disk.
    app._settings_order()
    assert app._settings_save_future is None
    app.settings.word_wrap = not app.settings.word_wrap
    app._queue_settings_save()
    app.flush_settings_writes()
    assert calls["n"] >= 2
    assert app.settings_dirty is False
