"""``--check voice`` names the real backend (#4704 Row 7).

``backend_name`` used to build the engine by calling ``speak("")``, which
returns before building anything, so the diagnostic always said "unknown".
Fakes only: no screen reader, no Prism.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import quill.platform.windows.prism_bridge as prism_bridge
from quill.apps.lite_voice import ScreenReaderVoice


class _Engine:
    def __init__(self, _mode: str) -> None:
        self.braille_enabled: bool | None = None

    def set_braille_enabled(self, enabled: bool) -> None:
        self.braille_enabled = enabled

    def state(self) -> Any:
        return SimpleNamespace(backend_name="NVDA")


def test_backend_name_builds_the_engine_and_names_its_backend(monkeypatch) -> None:
    monkeypatch.setattr(prism_bridge, "AnnouncementEngine", _Engine)
    voice = ScreenReaderVoice()
    voice._reader_running = lambda: True  # type: ignore[method-assign]
    assert voice.backend_name() == "NVDA"


def test_backend_name_says_unavailable_when_the_engine_cannot_start(monkeypatch) -> None:
    def _broken(_mode: str) -> Any:
        raise RuntimeError("prism missing")

    monkeypatch.setattr(prism_bridge, "AnnouncementEngine", _broken)
    voice = ScreenReaderVoice()
    voice._reader_running = lambda: True  # type: ignore[method-assign]
    name = voice.backend_name()
    assert name.startswith("unavailable") and "prism missing" in name
