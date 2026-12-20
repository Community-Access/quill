"""Watch Profile dialog: a mistake keeps the dialog open with the data (#4690 row 9)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from quill.core.watch_actions import WatchActionRegistry
from quill.core.watch_profiles import WatchProfile
from quill.core.watch_transcribe import CloudTranscribeAction, WhispererTranscribeAction
from quill.ui import main_frame_watch_profile as editor


@pytest.fixture
def edit_ok(monkeypatch, tmp_path):
    widgets = {}
    ui = MagicMock()
    ui.GetClientDisplayRect.return_value = SimpleNamespace(width=1024, height=768)
    ui.ID_OK = 1
    ui.EVT_TEXT = "text"
    ui.EVT_CHOICE = "choose"
    ui.EVT_CHECKBOX = "check"
    registry = WatchActionRegistry()
    registry.register(CloudTranscribeAction())
    registry.register(WhispererTranscribeAction())

    def make(*args, **kwargs):
        ctrl = MagicMock()
        ctrl.value = kwargs.get("value", kwargs.get("initial", False))
        ctrl.selected = 0
        ctrl.bindings = {}
        ctrl.SetName.side_effect = lambda label: widgets.update({label: ctrl})
        ctrl.SetValue.side_effect = lambda value: setattr(ctrl, "value", value)
        ctrl.ChangeValue.side_effect = ctrl.SetValue
        ctrl.GetValue.side_effect = lambda: ctrl.value
        ctrl.SetSelection.side_effect = lambda row: setattr(ctrl, "selected", row)
        ctrl.GetSelection.side_effect = lambda: ctrl.selected
        ctrl.Bind.side_effect = lambda event, fn: ctrl.bindings.update({event: fn})
        return ctrl

    for name in ("TextCtrl", "ComboBox", "SpinCtrl", "SpinCtrlDouble", "CheckBox", "Choice"):
        setattr(ui, name, make)
    monkeypatch.setattr(editor, "dip_size", lambda *_: SimpleNamespace(width=640, height=480))
    monkeypatch.setattr(editor, "ScribeProfileControls", MagicMock())
    monkeypatch.setattr(editor, "spin_value", lambda ctrl: ctrl.value)
    monkeypatch.setattr(editor, "set_spoken_name", lambda *_: None)
    monkeypatch.setattr(editor, "set_accessible_name", lambda *_: None)
    monkeypatch.setattr(editor, "apply_modal_ids", lambda *_, **kw: None)

    def run(missing_folder: bool):
        profile = WatchProfile(
            name="First", folder_path=str(tmp_path), action_id="cloud_transcribe"
        )
        outcome: dict[str, object] = {"boxes": []}

        def modal(dialog, title):
            if missing_folder:
                widgets["Watch folder path"].SetValue(str(tmp_path / "does-not-exist"))
            call = ui.Dialog.return_value.__enter__.return_value.Bind.call_args
            handler = call.args[1]
            event = MagicMock()
            handler(event)
            outcome["skipped"] = event.Skip.called
            outcome["focused"] = widgets["Watch folder path"].SetFocus.called
            return 5101  # cancel: the dialog's return is not under test here

        host = SimpleNamespace(
            _wx=ui,
            frame=object(),
            _watch_service=SimpleNamespace(registry=registry),
            _watch_ai_consent_detail=lambda: "Test model.",
            settings=SimpleNamespace(
                windows_dictation_speech_language="es", speech_provider="sherpa"
            ),
            _show_modal_dialog=modal,
            _show_message_box=lambda msg, *_: outcome["boxes"].append(msg),
        )
        editor.WatchProfileDialogMixin._edit_watch_profile(host, profile)
        return outcome

    return run


def test_missing_folder_blocks_ok_and_focuses_the_path(edit_ok) -> None:
    outcome = edit_ok(True)
    assert outcome["skipped"] is False
    assert outcome["focused"] is True
    assert "does not exist" in outcome["boxes"][0]


def test_valid_profile_lets_ok_through(edit_ok) -> None:
    outcome = edit_ok(False)
    assert outcome["skipped"] is True
    assert outcome["boxes"] == []
