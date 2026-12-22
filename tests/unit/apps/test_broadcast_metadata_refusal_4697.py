"""A refused broadcast preflight never replaces saved show settings."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import wx

from quill.core.streaming import StreamSource
from quill.ui import studio_go_live
from quill.ui.broadcast_live import BroadcastLiveMixin


def test_rejected_broadcast_metadata_leaves_saved_settings_intact(monkeypatch, quill_data_dir):
    app = BroadcastLiveMixin()
    app.frame = object()
    app._broadcast_ffmpeg = lambda: "fake-encoder"
    app._with_microphone = lambda settings: settings
    app._stream_choices = lambda sources: (
        [StreamSource("microphone", "Microphone", on=True)],
        {},
    )
    app._stream_password = lambda settings: "synthetic-password"
    app._stream_passwords = lambda settings: {}
    app._broadcast_microphones = app._broadcast_outputs = list
    app._broadcast_readers = list
    app._microphone_findings = lambda settings: []
    app._show_message_box = Mock()
    app._save_stream_passwords = Mock()

    saved_path = quill_data_dir / app._broadcast_file
    previous = (
        b'{ "host": "test.invalid", "title": "Keep me", "website": "https://test.invalid" }\n'
    )
    saved_path.write_bytes(previous)

    check_event = studio_go_live.GoLiveDialog._on_check

    def make_dialog(parent, settings, password, *, check, **kwargs):
        assert settings.title == "Keep me"
        return SimpleNamespace(
            checked=None,
            extra_passwords={},
            build=lambda: replace(settings, website="not a web address"),
            password=SimpleNamespace(GetValue=lambda: password),
            result=Mock(),
            go=Mock(),
            _check_cb=check,
            Destroy=Mock(),
        )

    def modal(dialog, title):
        check_event(dialog, None)
        assert "website" in dialog.result.ChangeValue.call_args.args[0]
        dialog.go.Enable.assert_called_once_with(False)
        assert dialog.checked is None
        return wx.ID_OK  # Even an OK result needs an accepted preflight.

    app._show_modal_dialog = modal
    monkeypatch.setattr(studio_go_live, "GoLiveDialog", make_dialog)

    app.broadcast_live()

    assert saved_path.read_bytes() == previous
    app._save_stream_passwords.assert_not_called()
