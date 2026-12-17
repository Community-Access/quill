"""Radio menu -> actual Transcribe startup/IPC -> shared picker. Never start a process."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
import wx

from quill.apps import transcribe, transcribe_radio
from quill.core import app_launcher, data_location, ipc, paths
from quill.core.quillville import actions, local
from quill.core.radio import recording_handoff as handoff
from quill.core.radio.recording import RecordingSettings, save_recording_settings
from quill.core.radio.recording_schedule_entry import RecordingScheduleEntry
from quill.core.radio.recordings_index import STATUS_RECORDING, list_recordings
from quill.core.radio.schedule_storage import save_schedule
from quill.core.transcription import reader_store
from quill.core.windows_dictation import cloud_files
from quill.core.windows_dictation.preferences import DictationPreferences
from quill.platform.windows import dpi_awareness
from quill.stability import logging_config
from quill.ui import dictation_transcribe_dialog, transcription_queue_runtime
from quill.ui.radio import recordings_split
from quill.ui.radio.marks_shared import marks_on
from quill.ui.radio.recordings_manager_dialog import RecordingsManagerDialog
from tests.recording_models import speech_files as speech_files
from tests.unit.apps.test_cast_transcription_recovery import Picker


class Menu:
    def __init__(self):
        self.labels = {}
        self.callbacks = {}

    def Append(self, item, label):
        self.labels[item] = label.replace("&", "")

    def Bind(self, event, callback, *, id):
        assert event is wx.EVT_MENU
        self.callbacks[id] = callback

    def Destroy(self):
        pass


def _popup(dialog):
    seen = []
    dialog._list.PopupMenu.side_effect = seen.append
    recordings_split.show_context_menu(dialog)
    if not seen:
        return None
    [menu] = seen
    for key, label in menu.labels.items():
        if label == "Transcribe Recording...":
            return menu.callbacks[key]
    return None


@pytest.fixture
def radio(monkeypatch, tmp_path):
    data = tmp_path / "profile"
    data.mkdir()
    monkeypatch.setattr(paths, "app_data_dir", lambda: data)
    monkeypatch.setattr(paths, "portable_bundle_root", lambda: None)
    monkeypatch.setattr(ipc, "app_data_dir", lambda: data)
    monkeypatch.setattr(reader_store, "_data_dir", lambda: data)
    monkeypatch.setattr(app_launcher, "is_app_released", lambda key: key == "transcribe")
    recordings = tmp_path / "Radio recordings"
    recordings.mkdir()
    saved = recordings / "Tarde & música.wav"
    saved.write_bytes(b"synthetic recording")
    settings = RecordingSettings(destination_root=str(recordings))
    save_recording_settings(data, settings)
    install = tmp_path / "QUILL Transcribe"
    install.mkdir()
    launcher = install / "QuillTranscribe.exe"
    launcher.write_bytes(b"fixture only")
    entries = [local.UninstallEntry("QUILL Transcribe 1.0.0", str(install))]
    environment = local.LocalEnvironment(
        uninstall_entries=lambda: entries,
        is_file=Path.is_file,
        is_dir=Path.is_dir,
        frozen=True,
    )
    monkeypatch.setattr(local, "default_environment", lambda: environment)
    spawn = Mock()
    monkeypatch.setattr(
        actions, "default_action_environment", lambda: actions.ActionEnvironment(spawn=spawn)
    )
    ids = iter(range(1000))
    dialog = RecordingsManagerDialog.__new__(RecordingsManagerDialog)
    dialog._wx = SimpleNamespace(
        Menu=Menu,
        EVT_MENU=wx.EVT_MENU,
        NewIdRef=lambda: next(ids),
        CallAfter=lambda cb: cb(),
    )
    dialog._list = Mock()
    dialog._list.GetFirstSelected.return_value = 0
    dialog._list.GetNextSelected.return_value = -1
    dialog._list.GetFocusedItem.return_value = 0
    dialog._list.IsBeingDeleted.return_value = False
    dialog._status = Mock()
    dialog._entries = list_recordings(settings)
    dialog._app_host = SimpleNamespace(_safe_mode=False)
    dialog._announce = Mock()
    dialog._recorder = SimpleNamespace(active_jobs=lambda: [])
    return SimpleNamespace(
        dialog=dialog,
        spawn=spawn,
        saved=saved,
        data=data,
        launcher=launcher,
        entries=entries,
        settings=settings,
        environment=environment,
    )


@pytest.mark.parametrize(
    "unavailable",
    [
        "no_install",
        "runtime_only",
        "unrelated",
        "missing_launcher",
        "multiple",
        "mark",
        "focus",
        "active",
        "started",
        "gone",
        "no_selection",
        "different_file",
        "hidden",
    ],
)
def test_ineligible_context_menu_hides_command(radio, unavailable, monkeypatch):
    d = radio.dialog
    if unavailable == "no_install":
        radio.entries.clear()
    elif unavailable == "runtime_only":
        radio.entries.clear()
        monkeypatch.setattr(
            app_launcher,
            "build_launch_argv",
            lambda key: [sys.executable, "-m", "quill.apps.transcribe"],
        )
    elif unavailable == "unrelated":
        radio.entries[:] = [local.UninstallEntry("Unrelated", str(radio.launcher.parent))]
    elif unavailable == "missing_launcher":
        radio.launcher.unlink()
    elif unavailable == "multiple":
        d._list.GetNextSelected.side_effect = lambda row: 1 if row == 0 else -1
    elif unavailable == "mark":
        marks_on(d).toggle("a different recording")
    elif unavailable == "focus":
        d._list.GetFocusedItem.return_value = 1
    elif unavailable == "active":
        d._entries[0].status = STATUS_RECORDING
    elif unavailable == "started":
        d._recorder.active_jobs = lambda: [SimpleNamespace(destination=radio.saved)]
    elif unavailable == "gone":
        radio.saved.unlink()
    elif unavailable == "no_selection":
        d._list.GetFirstSelected.return_value = -1
    elif unavailable == "different_file":
        radio.saved.write_bytes(b"changed")
    elif unavailable == "hidden":
        monkeypatch.setattr(app_launcher, "is_app_released", lambda _: False)
    assert _popup(d) is None
    radio.spawn.assert_not_called()
    d._announce.assert_not_called()


@pytest.mark.parametrize(
    "change", ["install", "replaced", "gone", "active", "selection", "edited", "launch"]
)
def test_recheck_during_the_menu_and_report_one_failure(radio, change):
    d = radio.dialog
    choose = _popup(d)
    assert choose
    if change == "install":
        radio.entries.clear()
    elif change == "replaced":
        radio.launcher.write_bytes(b"new installation")
    elif change == "gone":
        radio.saved.unlink()
    elif change == "active":
        d._recorder.active_jobs = lambda: [SimpleNamespace(destination=radio.saved)]
    elif change == "selection":
        radio.saved.with_name("Another.ogg").write_bytes(b"other")
        d._entries = [row for row in list_recordings(radio.settings) if row.path != radio.saved]
    elif change == "edited":
        radio.saved.write_bytes(b"replacement audio")
        d._entries = list_recordings(radio.settings)
    else:
        radio.spawn.side_effect = OSError("fixture")
    choose(None)
    assert radio.spawn.call_count == int(change == "launch")
    d._list.SetFocus.assert_called_once()
    d._announce.assert_called_once()
    d._status.SetLabel.assert_called_once_with(d._announce.call_args.args[0])
    assert "fixture" not in d._announce.call_args.args[0]


def _arguments(radio):
    choose = _popup(radio.dialog)
    assert choose is not None
    choose(None)
    radio.spawn.assert_called_once()
    argv, cwd = radio.spawn.call_args.args
    assert argv[0] == str(radio.launcher) and cwd == radio.launcher.parent
    assert argv[1] == handoff.FLAG and argv[3] == radio.saved.name
    assert str(radio.saved) not in argv and str(radio.saved.parent) not in argv
    return argv[1:]


def test_only_the_selected_file_in_configured_folders_is_an_eligible_argument(radio, tmp_path):
    other = tmp_path / "scheduled"
    other.mkdir()
    same = other / radio.saved.name
    same.write_bytes(radio.saved.read_bytes())
    schedule = RecordingScheduleEntry("id", "Show", "fixture", "daily", "10:00", folder=str(other))
    save_schedule(radio.data, [schedule])
    request = handoff.from_arguments(_arguments(radio), safe=False)
    assert handoff.resolve(request) == radio.saved
    radio.saved.unlink()
    assert handoff.resolve(request) is None
    [entry] = [
        row for row in list_recordings(radio.settings, scheduled=[schedule]) if row.path == same
    ]
    args = handoff.arguments(entry, safe=False)
    assert handoff.resolve(handoff.from_arguments(args, safe=False)) == same
    save_schedule(radio.data, [])
    assert handoff.resolve(handoff.from_arguments(args, safe=False)) is None
    for name in (str(same), "folder/meeting.wav", "playlist.txt", "show.trimming.mp3"):
        assert handoff.from_arguments([*args[:2], name], safe=False) is None
    assert handoff.from_arguments([*args, "extra"], safe=False) is None
    assert handoff.resolve(ipc.OpenRequest(same)) is None


def test_portable_siblings_keep_their_own_data(radio, tmp_path, monkeypatch):
    root = tmp_path / "USB"
    sender = root / "QuillRadio"
    receiver = root / "QuillTranscribe"
    for folder in (sender, receiver):
        (folder / "data").mkdir(parents=True)
    (sender / "QuillRadio.exe").write_bytes(b"portable radio")
    env = local.LocalEnvironment(
        uninstall_entries=lambda: pytest.fail("portable must not inspect PC installs"),
        is_file=Path.is_file,
        is_dir=Path.is_dir,
        frozen=True,
        portable=True,
        quillville_dir=sender,
    )
    monkeypatch.setattr(local, "default_environment", lambda: env)
    monkeypatch.setattr(paths, "portable_bundle_root", lambda: sender)
    radio.launcher = receiver / "QuillTranscribe.exe"
    assert _popup(radio.dialog) is None
    radio.launcher.write_bytes(b"portable transcribe")
    radio.saved = sender / "Recordings" / radio.saved.name
    radio.saved.parent.mkdir()
    radio.saved.write_bytes(b"portable audio")
    radio.dialog._entries = list_recordings(RecordingSettings())
    args = _arguments(radio)
    monkeypatch.setattr(paths, "portable_bundle_root", lambda: receiver)
    monkeypatch.setattr(paths, "app_data_dir", lambda: pytest.fail("wrong profile"))
    assert handoff.resolve(handoff.from_arguments(args, safe=False)) == radio.saved


@pytest.mark.parametrize("warm", [False, True])
@pytest.mark.parametrize("action", ["cancel", "cloud", "safe", "replaced"])
def test_radio_menu_opens_the_shared_recording_dialog_once(
    radio, speech_files, monkeypatch, warm, action
):
    radio.dialog._app_host._safe_mode = action == "safe"
    args = _arguments(radio)
    monkeypatch.setattr(sys, "argv", ["QuillTranscribe.exe", *args])
    monkeypatch.setattr(data_location, "apply_pending_at_launch", lambda: None)
    monkeypatch.setattr(ipc, "try_claim_primary_instance", lambda slot: not warm)
    monkeypatch.setattr(ipc, "release_primary_instance", Mock())
    monkeypatch.setattr(dpi_awareness, "enable_dpi_awareness", Mock())
    monkeypatch.setattr(logging_config, "configure_logging", Mock())
    monkeypatch.setattr(paths, "app_data_dir", lambda: radio.data)
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    monkeypatch.setattr(cloud_files, "_key_for", lambda _: "synthetic")
    monkeypatch.setattr(cloud_files, "_switched_off", lambda: set())
    monkeypatch.setattr(transcription_queue_runtime, "queue_text", lambda *_: "")
    queue = Mock()
    monkeypatch.setattr(transcription_queue_runtime, "enqueue_many", queue)
    monkeypatch.setattr(dictation_transcribe_dialog, "TranscribeFileDialog", Picker)
    calls = []

    def after(callback, *values):
        calls.append((callback, values))

    monkeypatch.setattr(transcribe, "wx", SimpleNamespace(App=Mock(), CallAfter=after))
    monkeypatch.setattr(transcribe_radio, "wx", SimpleNamespace(CallAfter=after))
    frame_class = transcribe.QuillTranscribeFrame
    host = frame_class.__new__(frame_class)
    host.frame = Mock()
    host.frame.IsBeingDeleted.return_value = False
    host.frame.IsEnabled.return_value = True
    host._settings = SimpleNamespace(setup_done=True, start_in_tray=True)
    host._tray_available = True
    host._exit_requested = False
    host._safe_mode = False
    host._dictation_preferences = DictationPreferences
    host._dictation_say = Mock()
    host._announce = Mock()
    host._restore_from_tray = Mock()
    host._focus_initial_control = Mock()
    host.take_dictation_handoff = Mock()
    host._transcribe_keywords = lambda: ()
    host._answer_owner_requests = Mock()
    host.take_family_dictation = Mock()
    host._keep_wake_standby = Mock()
    host._refresh_background_field = Mock()
    host.cmd_cloud_transcription_setup = Mock()
    factory = Mock(return_value=host)
    monkeypatch.setattr(transcribe, "QuillTranscribeFrame", factory)
    prompt = Mock(return_value=wx.NO)
    monkeypatch.setattr("quill.ui.dialog_contract.show_message_box", prompt)

    def interact(dialog, title):
        assert title == "Transcribe a Recording" and list(dialog._paths) == [radio.saved]
        assert dialog.selected_model() is None and dialog.result.destination == "review"
        assert dialog.local.offer and not dialog.choice()
        if action == "safe":
            assert dialog.local.safe_mode()
            dialog._on_add_cloud()
            host.cmd_cloud_transcription_setup.assert_not_called()
        elif action == "cloud":
            dialog.show_cloud([(cloud_files.GEMINI_MODEL, "Gemini", "test only")])
            assert dialog.selected_model() is None
            dialog.model.SetSelection(0)
            dialog._on_model_choice(None)
            dialog._on_ok(Mock())
            assert dialog.choice().model.cloud
            prompt.assert_not_called()
            return wx.ID_OK
        return wx.ID_CANCEL

    host._dictation_run_modal = Mock(side_effect=interact)
    assert transcribe.main() == 0
    if warm:
        factory.assert_not_called()
        host.frame.IsEnabled.return_value = False
        host._on_ipc_timer(None)
        assert not calls
        host.frame.IsEnabled.return_value = True
        host._on_ipc_timer(None)
        host._on_ipc_timer(None)
        host._restore_from_tray.assert_called_once()
    else:
        factory.assert_called_once_with(safe_mode=action == "safe")
        host.frame.Show.assert_called_once()
        host.frame.Hide.assert_not_called()
    if action == "replaced":
        radio.saved.write_bytes(b"updated before Transcribe opened")
    for callback, values in calls:
        callback(*values)
    host.take_dictation_handoff.assert_not_called()
    if action == "replaced":
        host._dictation_run_modal.assert_not_called()
        assert "Select it again" in host._announce.call_args.args[0]
    else:
        host._dictation_run_modal.assert_called_once()
    if action == "cloud":
        prompt.assert_called_once()
        message, _, flags, _ = prompt.call_args.args
        assert "USD" in message and radio.saved.name in message and flags & wx.NO_DEFAULT
    else:
        prompt.assert_not_called()
    queue.assert_not_called()


def test_plain_second_launch_still_answers_dictation(radio, monkeypatch):
    host = Mock()
    host._exit_requested = False
    host.frame.IsEnabled.return_value = True
    ipc.enqueue_open_request(None, slot="transcribe")
    transcribe_radio.poll(host, "transcribe")
    host._restore_from_tray.assert_called_once()
    host.take_dictation_handoff.assert_called_once()
    host.cmd_transcribe_audio_file.assert_not_called()


def test_native_recordings_context_menu_and_fixed_recording(
    radio, monkeypatch, speech_files, wx_session_app
):
    """Fire the manager's own context event and choose its real wx menu item."""
    from quill.core.windows_dictation import audio_file
    from quill.ui.app_context_help import ensure_help_provider
    from tests.recording_models import wait_for_models

    ensure_help_provider()
    spoken = []
    manager = RecordingsManagerDialog(
        None,
        recorder=SimpleNamespace(active_jobs=lambda: [], is_recording=False),
        settings=radio.settings,
        scheduler=SimpleNamespace(entries=[]),
        controller=SimpleNamespace(state=SimpleNamespace(station=None, state=None)),
        announce_cb=spoken.append,
        app_host=SimpleNamespace(_safe_mode=False),
    )
    manager._timer.Stop()
    menu_labels = []

    def choose(menu, *_args):
        items = menu.GetMenuItems()
        menu_labels.extend(item.GetItemLabel() for item in items)
        [item] = [item for item in items if item.GetItemLabel() == "&Transcribe Recording..."]
        event = wx.CommandEvent(wx.wxEVT_MENU, item.GetId())
        event.SetEventObject(menu)
        assert menu.ProcessEvent(event)
        return True

    try:
        manager._list.Select(0)
        manager._list.Focus(0)
        monkeypatch.setattr(manager._list, "PopupMenu", choose)
        event = wx.ContextMenuEvent(wx.wxEVT_CONTEXT_MENU, manager._list.GetId())
        event.SetEventObject(manager._list)
        manager._list.GetEventHandler().ProcessEvent(event)
        wx.Yield()
        assert "&Transcribe Recording..." in menu_labels
        radio.spawn.assert_called_once()
        argv, _cwd = radio.spawn.call_args.args
        request = handoff.from_arguments(argv[1:], safe=False)
        assert handoff.resolve(request) == radio.saved
    finally:
        manager._win.Destroy()

    monkeypatch.setattr(audio_file, "duration_of", lambda *_: 120)
    monkeypatch.setattr(cloud_files, "offered_models", lambda: [])
    monkeypatch.setattr(cloud_files, "openai_switched_off", lambda: False)
    monkeypatch.setattr(cloud_files, "safe_mode_on", lambda: False)
    monkeypatch.setattr(transcription_queue_runtime, "queue_text", lambda *_: "")
    queue = Mock()
    monkeypatch.setattr(transcription_queue_runtime, "enqueue_many", queue)
    online = Mock()
    monkeypatch.setattr(dictation_transcribe_dialog.TranscribeFileDialog, "_load_openai", online)
    host = transcribe.QuillTranscribeFrame.__new__(transcribe.QuillTranscribeFrame)
    host._safe_mode = host._exit_requested = False
    host.frame = Mock()
    host.frame.IsBeingDeleted.return_value = False
    host._dictation_parent = lambda: None
    host._dictation_say = Mock()
    host._dictation_preferences = DictationPreferences

    def interact(dialog, title):
        wait_for_models(dialog)
        assert title == "Transcribe a Recording"
        assert not dialog.file.IsEditable() and dialog.file.GetName() == "Saved Radio recording"
        assert dialog.file.GetValue() == str(radio.saved)
        dialog.set_paths([radio.saved.with_name("Unselected.wav")])
        assert dialog._paths == [radio.saved]
        assert dialog.local.button.IsEnabled() and dialog.add_cloud.IsEnabled()
        assert not dialog.selected_model() and not dialog.choice()
        online.assert_not_called()
        return wx.ID_CANCEL

    host._dictation_run_modal = Mock(side_effect=interact)
    transcribe_radio.open_recording(host, request)
    host._dictation_run_modal.assert_called_once()
    queue.assert_not_called()
