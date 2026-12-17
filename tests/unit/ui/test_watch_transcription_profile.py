"""The Watch Profile dialog's real collection, event and dispatch paths, with fake controls."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from quill.core.watch_actions import WatchActionRegistry, WatchItem
from quill.core.watch_profiles import WatchProfile
from quill.core.watch_transcribe import CloudTranscribeAction, WhispererTranscribeAction
from quill.ui import main_frame_watch_profile as editor


@pytest.fixture
def edit(monkeypatch, tmp_path):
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

    def run(interact, action="cloud_transcribe", options=None):
        profile = WatchProfile(
            name="First", folder_path=str(tmp_path), action_id=action, action_options=options or {}
        )

        def modal(dialog, title):
            assert not any(
                call.args[0] is dialog for call in ui.BoxSizer.return_value.Add.call_args_list
            )
            interact(widgets)
            return 1

        host = SimpleNamespace(
            _wx=ui,
            frame=object(),
            _watch_service=SimpleNamespace(registry=registry),
            _watch_ai_consent_detail=lambda: "Test model.",
            settings=SimpleNamespace(
                windows_dictation_speech_language="es", speech_provider="sherpa"
            ),
            _show_modal_dialog=modal,
            _show_message_box=lambda reason, *_: pytest.fail(reason),
        )
        updated = editor.WatchProfileDialogMixin._edit_watch_profile(host, profile)
        return WatchProfile.from_dict(updated.to_dict())

    return run


def test_openai_watch_choice_persists_only_an_explicit_yes(edit, monkeypatch, tmp_path):
    from quill.core import assistant_ai
    from quill.core.ai import model_manager
    from quill.core.transcription import openai_file
    from quill.core.windows_dictation import cloud_files

    def choose(widgets):
        assert "OpenAI" in widgets["AI consent details"].value
        assert not widgets["AI consent for this profile"].value
        widgets["AI consent for this profile"].SetValue(True)

    saved = edit(choose)
    assert saved.action_id == "cloud_transcribe"
    assert saved.action_options == {"consent": True}
    assert edit(lambda _: None, options=saved.action_options).action_options == saved.action_options
    clip = tmp_path / "test.mp3"
    clip.write_bytes(b"x")
    registry = WatchActionRegistry()
    registry.register(CloudTranscribeAction())
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_files, "openai_switched_off", lambda: False)
    monkeypatch.setattr(model_manager, "load_ai_enabled", lambda: True)
    monkeypatch.setattr(assistant_ai, "load_keyed_provider_api_key", lambda _: "placeholder")

    def recognize(path, key, *, language, approved):
        assert path == clip and key == "placeholder"
        assert approved() and language is None
        return SimpleNamespace(text=lambda: "Test transcript")

    monkeypatch.setattr(openai_file, "transcribe_file", recognize)
    result = registry.run(saved.action_id, WatchItem(clip, saved.profile_id), saved.action_options)
    assert result.ok and result.result_path.read_text(encoding="utf-8") == "Test transcript\n"


@pytest.mark.parametrize(
    ("label", "event"),
    [
        ("Watch folder path", "text"),
        ("File type suffixes, comma separated", "text"),
        ("Include subfolders", "check"),
        ("Process existing files on start", "check"),
        ("Watch action", "choose"),
        ("AI action to run on the transcript", "choose"),
    ],
)
def test_edit_clears_permission_on_a_change_of_scope(edit, label, event):
    def change(widgets):
        assert widgets["AI consent for this profile"].value
        if event == "choose":
            widgets[label].SetSelection(0 if label == "Watch action" else 1)
        widgets[label].bindings[event](MagicMock())
        assert not widgets["AI consent for this profile"].value

    saved = edit(change, options={"consent": True})
    assert not saved.action_options.get("consent") and not saved.action_options.get(
        "transcript_consent"
    )


def test_offline_recognition_does_not_imply_text_permission(edit):
    def transcript_action(widgets):
        action = widgets["AI action to run on the transcript"]
        action.SetSelection(1)
        action.bindings["choose"](MagicMock())
        description = widgets["AI consent details"].value
        assert (
            "Audio stays" in description
            and "transcript words" in description
            and "OpenAI" not in description
        )
        assert not widgets["AI consent for this profile"].value
        widgets["AI consent for this profile"].SetValue(True)

    saved = edit(transcript_action, "bw_transcribe")
    assert saved.action_options["transcript_consent"] is True
    assert (
        saved.action_options["language"] == "es" and saved.action_options["provider_id"] == "sherpa"
    )
    assert "consent" not in saved.action_options
    assert "transcript words" in WhispererTranscribeAction().preview(
        WatchItem(Path(saved.folder_path) / "file.wav"), saved.action_options
    )
