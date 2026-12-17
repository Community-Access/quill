"""Tools > AI > Accounts and Usage > Set Up Cloud Transcription in QUILL Lite.

Through the handler the menu binds. The window is replaced; what is exercised is
what the command decides: Safe Mode refuses before anything opens, the window
is shown modally on the editor and says its outcomes through the editor's
voice, and Transcribe a Recording's Add a Cloud Service reaches the same
command with the Transcribe window as parent.
"""

from __future__ import annotations

from typing import Any

import pytest
import wx

from quill.core.windows_dictation import cloud_files
from quill.ui import cloud_transcription_setup as setup_window
from quill.ui import dictation_transcribe_dialog as dialog_module
from quill.ui import windows_dictation_commands as shared


class _FakeSetup:
    made: list[tuple[Any, dict[str, Any]]] = []

    def __init__(self, parent: Any, **kwargs: Any) -> None:
        type(self).made.append((parent, kwargs))
        self.destroyed = False

    def Destroy(self) -> None:  # noqa: N802 - wx API shape
        self.destroyed = True


@pytest.fixture
def lite(monkeypatch, lite_window):
    _FakeSetup.made = []
    shown: list[tuple[Any, str]] = []
    monkeypatch.setattr(setup_window, "CloudTranscriptionSetupDialog", _FakeSetup)
    monkeypatch.setattr(
        shared.WindowsDictationMixin,
        "_dictation_run_modal",
        lambda self, dialog, label: shown.append((dialog, label)) or wx.ID_CANCEL,
    )
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    return lite_window(""), shown


def test_the_command_opens_the_window_modally_with_the_editors_voice(lite):
    win, shown = lite
    win.cmd_cloud_transcription_setup()
    assert len(_FakeSetup.made) == 1
    _parent, kwargs = _FakeSetup.made[0]
    kwargs["announce"]("Google Gemini answered in 1.2 seconds.")
    assert "Google Gemini answered in 1.2 seconds." in win.announcements
    assert shown[0][1] == "Set Up Cloud Transcription"
    assert shown[0][0].destroyed


def test_safe_mode_refuses_with_a_sentence_and_opens_nothing(lite, monkeypatch):
    win, shown = lite
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: True)
    win.cmd_cloud_transcription_setup()
    assert _FakeSetup.made == [] and shown == []
    assert any("Safe Mode is on" in line for line in win.announcements)


def test_transcribe_a_recording_reaches_it_with_its_own_window_as_parent(lite, monkeypatch):
    win, _shown = lite
    handed: dict[str, Any] = {}

    class _FakeTranscribe:
        def __init__(self, parent: Any, **kwargs: Any) -> None:
            handed.update(kwargs)

        def choice(self) -> None:
            return None

        def Destroy(self) -> None:  # noqa: N802 - wx API shape
            pass

    monkeypatch.setattr(dialog_module, "TranscribeFileDialog", _FakeTranscribe)
    win.cmd_transcribe_audio_file()
    marker = object()
    handed["setup_cloud"](marker)
    assert _FakeSetup.made[0][0] is marker
