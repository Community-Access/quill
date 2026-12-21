"""Dictation Settings says saved only after a successful write."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.ui.main_frame_dictation_hotkeys import DictationHotkeysMixin


class _FakeDialog:
    def __init__(self, *_a: Any, **_k: Any) -> None:
        pass

    def CreateStdDialogButtonSizer(self, *_a: Any) -> Any:
        return object()

    def Destroy(self) -> None:
        pass


class _FakePanel:
    def __init__(self, _wx: Any, settings: Any) -> None:
        self.result = SimpleNamespace(
            max_locked_seconds=99,
            stop_on_focus_loss=False,
            intelligent_spacing=False,
            remove_fillers=False,
            reset_onboarding=False,
            open_vocabulary=False,
        )

    def populate(self, _dialog: Any) -> Any:
        return SimpleNamespace(Add=lambda *a, **k: None)

    def finalize(self) -> None:
        pass


class _Frame(DictationHotkeysMixin):
    def __init__(self) -> None:
        self._wx = SimpleNamespace(
            Dialog=_FakeDialog,
            DEFAULT_DIALOG_STYLE=0,
            OK=1,
            CANCEL=2,
            ID_OK=5100,
            ID_CANCEL=5101,
            EXPAND=0,
            ALL=0,
        )
        self.frame = None
        self.settings = SimpleNamespace(
            dictation_max_locked_seconds=30,
            dictation_stop_on_focus_loss=True,
            dictation_intelligent_spacing=True,
            dictation_remove_fillers=True,
            dictation_onboarding_shown=True,
        )
        self.status: list[str] = []
        self.spoken: list[str] = []

    def _show_modal_dialog(self, _dialog: Any, _name: str) -> int:
        return self._wx.ID_OK

    def _set_status(self, message: str) -> None:
        self.status.append(message)

    def _announce(self, message: str, **_k: Any) -> None:
        self.spoken.append(message)


@pytest.fixture
def _patched(monkeypatch: pytest.MonkeyPatch) -> None:
    import quill.ui.dialog_contract as contract
    import quill.ui.dictation_settings_dialog as dialog_module

    monkeypatch.setattr(dialog_module, "DictationSettingsDialog", _FakePanel)
    monkeypatch.setattr(contract, "apply_modal_ids", lambda *a, **k: None)


def test_a_failed_write_is_reported_and_known_good_values_are_kept(
    monkeypatch: pytest.MonkeyPatch, _patched: None
) -> None:
    import quill.core.settings as settings_module

    def boom(_settings: Any) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(settings_module, "save_settings", boom)
    frame = _Frame()
    frame.open_dictation_settings()
    assert "Dictation settings saved" not in frame.status
    assert any("could not be saved" in message for message in frame.spoken)
    assert frame.settings.dictation_max_locked_seconds == 30
    assert frame.settings.dictation_stop_on_focus_loss is True


def test_a_good_write_keeps_the_new_values_and_says_saved(
    monkeypatch: pytest.MonkeyPatch, _patched: None
) -> None:
    import quill.core.settings as settings_module

    monkeypatch.setattr(settings_module, "save_settings", lambda _s: None)
    frame = _Frame()
    frame.open_dictation_settings()
    assert frame.status[-1] == "Dictation settings saved"
    assert frame.settings.dictation_max_locked_seconds == 99
