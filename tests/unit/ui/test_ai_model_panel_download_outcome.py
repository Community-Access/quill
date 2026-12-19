"""#4694 row 58: the AI Model dialog announces the download's real outcome."""

from __future__ import annotations

import types

import pytest

from quill.ui import ai_model_panel
from quill.ui.ai_model_panel import AIModelDialog


class _Label:
    def __init__(self) -> None:
        self.label = ""

    def SetLabel(self, text: str) -> None:  # noqa: N802 - wx's name
        self.label = text


class _Button:
    def __init__(self) -> None:
        self.enabled = True

    def Enable(self, flag: bool = True) -> None:  # noqa: N802 - wx's name
        self.enabled = flag


class _Alive:
    def __bool__(self) -> bool:
        return True

    def IsBeingDeleted(self) -> bool:  # noqa: N802 - wx's name
        return False


class _SyncThread:
    def __init__(self, target, **_kw) -> None:  # noqa: ANN001
        self._target = target

    def start(self) -> None:
        self._target()


def _fake_dialog(spoken: list[str]) -> types.SimpleNamespace:
    fake = types.SimpleNamespace(
        dialog=_Alive(),
        download_button=_Button(),
        status=_Label(),
        _announce=spoken.append,
        _selected_id=lambda: "model-a",
        _wx=types.SimpleNamespace(CallAfter=lambda fn, *a, **k: fn(*a, **k)),
    )
    fake._after_download = lambda *a: AIModelDialog._after_download(fake, *a)  # noqa: SLF001
    return fake


@pytest.fixture
def no_side_effects(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_model_panel, "save_model_choice", lambda _id: None)
    monkeypatch.setattr(ai_model_panel.threading, "Thread", _SyncThread)


@pytest.mark.usefixtures("no_side_effects")
def test_a_failed_download_is_announced_as_a_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken() -> None:
        raise OSError("disk full")

    monkeypatch.setattr(ai_model_panel, "ensure_model", broken)
    spoken: list[str] = []
    fake = _fake_dialog(spoken)
    AIModelDialog._on_download(fake, None)  # noqa: SLF001
    assert fake.status.label == "Download failed: disk full"
    assert spoken[-1] == "Download failed: disk full"
    assert "Download finished" not in spoken
    assert fake.download_button.enabled


@pytest.mark.usefixtures("no_side_effects")
def test_a_finished_download_is_announced_as_finished(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ai_model_panel, "ensure_model", lambda: "C:/models/a")
    spoken: list[str] = []
    fake = _fake_dialog(spoken)
    AIModelDialog._on_download(fake, None)  # noqa: SLF001
    assert spoken[-1] == "Download finished"
