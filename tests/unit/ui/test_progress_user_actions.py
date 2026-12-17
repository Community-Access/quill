"""Drive job controls without a display, using real queues and synthetic names."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.transcribe.settings import TranscribeSettings, load_settings, save_settings
from quill.core.windows_dictation.file_queue import (
    STOPPED,
    TRANSCRIBING,
    TranscriptionJob,
    TranscriptionQueue,
)
from quill.core.work_progress import KIND_MODEL_DOWNLOAD, WorkProgress, item_sentence
from quill.core.work_progress_store import WorkStore
from quill.ui import work_progress_commands as commands
from quill.ui.transcription_queue_progress import (
    QueueProgress,
    StageReport,
    show_stage,
    worker_cancelled,
)
from quill.ui.transcription_queue_state import Entry
from quill.ui.work_progress_actions import ProgressActions, _row
from quill.ui.work_progress_sources import WorkSource


def _host(path: Path) -> Any:
    return SimpleNamespace(
        _dictation_data_dir=lambda: path,
        _dictation_app_name=lambda: "QUILL",
    )


@pytest.mark.parametrize("stop", [True, False])
def test_pause_from_a_second_app_waits_for_acknowledgement_and_wakes(
    tmp_path: Path, stop: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    queue = TranscriptionQueue(tmp_path)
    job = TranscriptionJob(source_path="Sample.wav", state=TRANSCRIBING)
    queue.add([job])
    worker = Entry(None, _host(tmp_path), queue_job=job)
    source = WorkSource(_host(tmp_path))
    said: list[str] = []
    source.host._dictation_say = said.append
    focus: list[bool] = []
    panel = SimpleNamespace(
        _host=source.host,
        selected=lambda: source.items()[0],
        _source=lambda: source,
        focus_list=lambda: focus.append(True),
        refresh=lambda: None,
    )
    ProgressActions._pause(panel)
    assert focus == [True]
    assert said == ["Pausing Sample at the next break."]
    assert item_sentence(source.items()[0]) == "Pausing Sample"
    assert not queue.set_paused(job.id, True)  # another stale Pause cannot resume

    def wake(_seconds: float) -> None:
        paused = source.items()[0]
        assert _row(paused)[1] == "Paused"
        assert commands.say_progress(source.host).startswith("Paused Sample")
        if stop:
            assert source.stop(paused) == "Stopping Sample."
        else:
            ProgressActions._pause(panel)

    monkeypatch.setattr(worker.cancel, "wait", wake)
    assert worker_cancelled(worker, queue, None) is stop
    assert not source.items()[0].pause
    assert (queue.get(job.id).state == STOPPED) is stop
    assert not queue.set_paused(job.id, True, acknowledge=True)


def test_resume_during_request_and_interrupted_restart_do_not_hang(tmp_path: Path) -> None:
    queue = TranscriptionQueue(tmp_path)
    job = TranscriptionJob(source_path="Sample.wav", state=TRANSCRIBING)
    queue.add([job])
    assert queue.set_paused(job.id, True)
    assert queue.set_paused(job.id, False)
    assert not queue.set_paused(job.id, True, acknowledge=True)
    assert queue.set_paused(job.id, True)
    assert queue.recover_interrupted()
    assert not queue.set_paused(job.id, True)
    assert queue.claim_next()
    assert not WorkSource(_host(tmp_path)).items()[0].pause


def test_paused_model_download_honours_its_original_cancel_control(tmp_path: Path) -> None:
    store = WorkStore(tmp_path)
    runner = store.begin(
        KIND_MODEL_DOWNLOAD,
        "Sample model",
        progress=WorkProgress(model="Tiny", bytes_total=14000, engine="Local"),
    )
    runner.report(step="downloading", percent=23)
    other = WorkStore(tmp_path)
    assert other.set_paused(runner.item_id, True)

    def cancel() -> bool:
        return other.get(runner.item_id).pause == "paused"

    assert runner.should_stop(cancel)
    runner.finish(STOPPED)
    final = other.get(runner.item_id)
    assert not final.pause
    assert final.progress.model == "Tiny"
    assert final.progress.bytes_total == 14000
    assert not other.set_paused(runner.item_id, True)


def test_transcribe_progress_preference_survives_restart(tmp_path: Path) -> None:
    host = _host(tmp_path)
    host._settings = TranscribeSettings()
    host._save = lambda: save_settings(tmp_path, host._settings)
    assert commands.opens_on_start(host)
    commands.set_opens_on_start(host, False)
    host._settings = load_settings(tmp_path)
    assert not commands.opens_on_start(host)


def test_speaker_stage_reaches_the_row_status_and_quiet_route_once(tmp_path: Path) -> None:
    queue = TranscriptionQueue(tmp_path)
    job = TranscriptionJob(source_path="Test.wav", state=TRANSCRIBING)
    queue.add([job])
    host = _host(tmp_path)
    quiet: list[str] = []
    status: list[str] = []
    host._dictation_say_quietly, host._dictation_status = quiet.append, status.append
    entry = Entry(None, host, queue_job=job, operation="synthetic-test")
    entry.tracker = QueueProgress(queue, job.id)
    report = StageReport(queue, entry, job.name, lambda p: show_stage(entry, host, p), None)
    report("Finding speakers")
    report("Finding speakers")
    assert quiet == ["Finding speakers in Test.wav."]
    assert status == ["Finding speakers in Test.wav..."]
    assert _row(WorkSource(host).items()[0])[1] == "Finding speakers"
    assert commands.cell_text(host).startswith("Finding speakers in Test")


def test_cast_and_radio_help_rows_dispatch_the_named_shortcuts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from quill.core.app_keymaps import APP_KEYMAPS

    called: list[str] = []
    monkeypatch.setattr(commands, "open_progress_window", lambda host: called.append("open"))
    monkeypatch.setattr(commands, "say_progress", lambda host: called.append("say"))

    def dispatch(mapping: dict[str, str]) -> None:
        labels: list[str] = []
        handlers: dict[Any, Any] = {}
        menu = SimpleNamespace(Append=lambda _id, label: labels.append(label))
        host = SimpleNamespace(
            frame=SimpleNamespace(Bind=lambda _evt, action, id: handlers.update({id: action})),
            _menu_label=lambda label, command: label + "\t" + mapping[command],
        )
        wx = SimpleNamespace(NewIdRef=object, EVT_MENU=object())
        ids = commands.append_progress_rows(host, menu, wx)
        for key in ids:
            handlers[key](None)
        assert labels == ["Progress...\tCtrl+Shift+PageUp", "Say Progress\tCtrl+Shift+PageDown"]

    dispatch(APP_KEYMAPS["cast"])
    dispatch(APP_KEYMAPS["radio"])
    assert called == ["open", "say", "open", "say"]


@pytest.mark.parametrize("outcome", ["done", "stopped", "failed"])
def test_provider_transfer_reports_outcome_without_storing_provider_messages(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    wx_call_after: Any,
    outcome: str,
) -> None:
    import threading

    from quill.core.speech.provider import SpeechError
    from quill.ui import model_transfer_progress as transfer
    from quill.ui import transcription_notify

    notices = []
    wx_call_after()
    monkeypatch.setattr(
        transcription_notify,
        "model_download_ended",
        lambda *args, **kwargs: notices.append((args, kwargs)),
    )
    store = WorkStore(tmp_path)
    monkeypatch.setattr(transfer, "work_root", lambda: tmp_path)
    started: list[str] = []
    monkeypatch.setattr(transfer, "show_transfer", lambda _h, r: started.append(r.item_id))
    cancel = threading.Event()
    chunks: list[float] = []

    def fetch(model_id: str, callback: Any) -> Any:
        assert model_id == "synthetic"
        assert len(started) == 1
        if outcome == "stopped":
            store.request_stop(started[0])
        callback(0.46, "untrusted message")
        assert store.items()[0].progress.percent == 46
        if outcome == "failed":
            raise OSError("private example error")
        return SimpleNamespace(path=tmp_path / "model")

    provider = SimpleNamespace(download_model=fetch, id="synthetic-engine")

    def run() -> Any:
        return transfer.provider_transfer(
            _host(tmp_path), provider, "synthetic", lambda fr, _text: chunks.append(fr), cancel
        )

    if outcome == "done":
        assert run().path == tmp_path / "model"
        assert chunks == [0.46]
    else:
        with pytest.raises(SpeechError if outcome == "stopped" else OSError):
            run()
    assert store.items()[0].state == outcome
    assert cancel.is_set() is (outcome == "stopped")
    if outcome == "stopped":
        assert notices == []
    else:
        [(words, fields)] = notices
        assert fields["item_id"] == started[0]
        assert bool(words[2]) == (outcome == "failed")
        assert "private example error" not in str(words)
    disk = store.path.read_text(encoding="utf-8")
    assert "untrusted message" not in disk and "private example error" not in disk


def test_whisperer_and_voice_workers_publish_truthful_controls(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, wx_call_after: Any
) -> None:
    from quill.core import bw_speech
    from quill.ui import model_transfer_progress as transfer
    from quill.ui import transcription_notify

    notices = []
    wx_call_after()
    monkeypatch.setattr(
        transcription_notify,
        "model_download_ended",
        lambda *args, **kwargs: notices.append((args, kwargs)),
    )
    store = WorkStore(tmp_path)
    host = _host(tmp_path)
    monkeypatch.setattr(transfer, "work_root", lambda: tmp_path)
    monkeypatch.setattr(transfer, "show_transfer", lambda _h, _r: None)

    def download(_spec: Any, *, progress: Any) -> Path:
        item = store.items()[0]
        assert item.progress.percent is None
        assert not WorkSource.can_pause(item) and not WorkSource.can_stop(item)
        assert not store.request_stop(item.id)
        progress(1, 1)
        return tmp_path / "synthetic-cache"

    monkeypatch.setattr(bw_speech, "download_model", download)
    spec = SimpleNamespace(name="Test", id="test")
    transfer.whisperer_transfer(host, spec, lambda _done, _total: None)

    def fetch_voice(*, progress: Any, should_cancel: Any) -> None:
        assert not should_cancel()
        progress(0.25, "synthetic chunk")
        item = next(i for i in store.items() if i.title == "Synthetic voice")
        assert item.progress.percent == 25
        assert WorkSource.can_pause(item) and WorkSource.can_stop(item)

    transfer.voice_transfer(host, "Synthetic voice", tmp_path, fetch_voice, lambda *_: None)
    assert [item.state for item in store.items()] == ["done", "done"]
    assert len(notices) == 2
    assert {fields["item_id"] for _, fields in notices} == {i.id for i in store.items()}


def test_transcribe_f6_enter_and_caret_do_not_interfere(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import wx

    from quill.apps.transcribe_files import TranscribeFilesMixin

    host = _host(tmp_path)
    field_values: list[str] = []
    actions: list[str] = []
    host._background_text = SimpleNamespace(
        HasFocus=lambda: True,
        IsShown=lambda: True,
        SetFocus=lambda: actions.append("field"),
        GetValue=lambda: "old",
        SetValue=field_values.append,
    )
    host._progress_button = SimpleNamespace(HasFocus=lambda: False, IsShown=lambda: True)
    host._start_button = SimpleNamespace(SetFocus=lambda: actions.append("start"))
    event = SimpleNamespace(GetKeyCode=lambda: wx.WXK_F6, HasAnyModifiers=lambda: False)
    monkeypatch.setattr(commands, "cell_text", lambda _host: "Current status")
    TranscribeFilesMixin._refresh_background_field(host)
    assert field_values == []
    TranscribeFilesMixin._on_background_key(host, event)
    host._background_text.HasFocus = lambda: False
    TranscribeFilesMixin._refresh_background_field(host)
    assert field_values == ["Current status"]
    TranscribeFilesMixin._on_background_key(host, event)
    monkeypatch.setattr(commands, "open_progress_window", lambda _host: actions.append("open"))
    TranscribeFilesMixin.cmd_open_transcriptions(host)
    assert actions == ["start", "field", "open"]


def test_running_app_honours_cross_app_move_stop_and_consent(tmp_path: Path) -> None:
    from quill.ui.transcription_queue_progress import claim_waiting
    from quill.ui.transcription_queue_state import RuntimeQueue

    host = _host(tmp_path)
    queue = TranscriptionQueue(tmp_path)
    jobs = [
        TranscriptionJob(source_path=name, created_at=when)
        for when, name in enumerate(("blocked", "first", "second", "third"), start=1)
    ]
    queue.add(jobs)
    # No in-memory entry for the job awaiting consent.
    runtime = RuntimeQueue(waiting=[Entry(None, host, queue_job=j) for j in jobs[1:]])
    other = WorkSource(_host(tmp_path))
    assert other.move(other.items()[3], -1)
    assert other.stop(other.items()[1]).startswith("Removed first")
    assert claim_waiting(runtime, queue).queue_job.id == jobs[3].id
    assert claim_waiting(runtime, queue).queue_job.id == jobs[2].id
    assert claim_waiting(runtime, queue) is None
    assert not runtime.waiting
    assert queue.get(jobs[0].id).state == "queued"
    assert queue.get(jobs[1].id).state == STOPPED


@pytest.mark.parametrize("answer", ["cancel", "accept", "failure"])
def test_transcribe_command_drives_the_queue_and_saves_only_finished_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    answer: str,
) -> None:
    """Use the command and the production queue. Replace only native and service boundaries."""
    import wx

    from quill.core.windows_dictation import file_transcribe as transcriber
    from quill.ui import dictation_transcribe_dialog as dialog
    from quill.ui import outcome_report, transcription_notify
    from quill.ui import windows_dictation_transcribe as public
    from quill.ui.transcription_queue_state import RuntimeQueue
    from tests.wx_session import patch_call_after

    host = _host(tmp_path)
    said: list[str] = []
    quiet: list[str] = []
    status: list[str] = []
    source = tmp_path / "Example.wav"
    choice = SimpleNamespace(
        model=SimpleNamespace(id="moonshine", cloud=False),
        paths=[source],
        language="en",
        timestamps=False,
        obey_commands=False,
        translate=False,
        find_speakers=True,
    )
    destroyed: list[bool] = []
    selected = SimpleNamespace(choice=lambda: choice, Destroy=lambda: destroyed.append(True))
    monkeypatch.setattr(dialog, "TranscribeFileDialog", lambda *_a, **_kw: selected)
    monkeypatch.setattr(public, "_QUEUE", RuntimeQueue())
    monkeypatch.setattr(outcome_report, "keep_outcome", lambda *_a, **_kw: None)
    remembered: list[bool] = []
    host._transcribe_remember_speakers = remembered.append
    host._dictation_run_modal = lambda *_: wx.ID_CANCEL if answer == "cancel" else wx.ID_OK
    host._dictation_parent = lambda: None
    host._dictation_preferences = lambda: SimpleNamespace(
        speech_language="en", remove_fillers=False, dash="em", rewrite=None
    )
    host._dictation_say, host._dictation_say_quietly = said.append, quiet.append
    host._dictation_status = status.append
    host._dictation_cue = lambda _event: None
    host._dictation_notification_path = lambda: tmp_path / "notices.json"
    saved = tmp_path / "dictation" / "transcripts" / "example.txt"

    def save(text: str) -> str:
        saved.parent.mkdir(exist_ok=True, parents=True)
        saved.write_text(text, encoding="utf-8")
        return "example"

    host._dictation_save_transcript = save

    class SyntheticEngine:
        def __init__(self, job: Any, **kwargs: Any) -> None:
            assert job.path == source
            assert job.find_speakers

        def run(self, progress: Any, cancelled: Any, *, stage: Any) -> Any:
            assert not cancelled()
            progress(0.25, 1.0)
            stage("Finding speakers")
            stage("Finding speakers")
            progress(1.0, 4.0)
            assert item_sentence(WorkSource(host).items()[0]).startswith(
                "Finding speakers in Example"
            )
            if answer == "failure":
                raise transcriber.FileTranscribeError("No speech model is available.")
            return transcriber.FileTranscript(
                (transcriber.Paragraph(0.0, "Synthetic transcript."),),
                audio_seconds=4.0,
                elapsed_seconds=1.0,
            )

    def submit(operation: str, work: Any, **callbacks: Any) -> None:
        result = work(progress_callback=lambda data: callbacks["on_progress"](operation, data))
        callbacks["on_success"](operation, result)

    monkeypatch.setattr(transcriber, "FileTranscriber", SyntheticEngine)
    host._dictation_task_manager = lambda: SimpleNamespace(submit=submit)
    # Exercise the same deferred Progress request whether another test has
    # created wx.App or not. Never leave a native window for the next test.
    opened: list[tuple[Any, str]] = []

    def show(owner: Any, *, select: str) -> None:
        opened.append((owner, select))

    previous = transcription_notify.runner()
    with monkeypatch.context() as session:
        session.setattr(transcription_notify, "_RUNNER", None)
        if wx.GetApp() is None:
            session.setattr(wx, "GetApp", lambda: object())
        session.setattr(commands, "_may_take_focus", lambda _host: True)
        session.setattr(commands, "open_progress_window", show)
        posted = patch_call_after(session)
        public.DictationTranscribeMixin.cmd_transcribe_audio_file(host, [source])
        assert transcription_notify.runner() is (None if answer == "cancel" else host)
    assert transcription_notify.runner() is previous
    requests = [args for fn, args, _ in posted.calls if fn is commands._open_safely]
    assert destroyed == [True]
    assert remembered == ([] if answer == "cancel" else [True])
    if answer == "cancel":
        assert not requests
        assert not opened
        assert not WorkSource(host).items()
        assert not saved.exists()
        return
    assert quiet.count("Finding speakers in Example.wav.") == 1
    assert status.count("Finding speakers in Example.wav...") == 1
    [result] = WorkSource(host).items()
    assert requests == [(host, result.id)]
    assert opened == [(host, result.id)]
    assert result.state == ("failed" if answer == "failure" else "done")
    if answer == "failure":
        assert not saved.exists()
        assert "model" in result.message
    else:
        assert WorkSource.result_path(result) == saved
        assert saved.read_text(encoding="utf-8").strip() == "Synthetic transcript."
