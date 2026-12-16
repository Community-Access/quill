"""Transcription and speech-model notices: the toast, the feedback and every door.

complete.md section 7 (R-NOTIFY): a toast only from the app that ran the job and
only when it is not in front; a finished result is always spoken and
``action_feedback`` decides only whether the tone plays too; failures are
always spoken and get through quiet hours; and QUILL Cast and Quill Radio can
open a transcription notice QUILL raised, which until now did nothing in Cast.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import notification_targets as targets
from quill.core import transcription_notify as tn
from quill.ui import notification_open
from quill.ui import transcription_notify as notify

_TID = "0123456789abcdef0123456789abcdef"


class _Said:
    def __init__(self) -> None:
        self.lines: list[str] = []

    def __call__(self, message: str) -> None:
        self.lines.append(message)


class _Host:
    """A runner: the hooks every transcription host answers."""

    def __init__(self, tmp_path: Path, **settings: Any) -> None:
        self.settings = SimpleNamespace(**settings)
        self.said: list[str] = []
        self.cues: list[str] = []
        self.opened: list[str] = []
        self._tmp = tmp_path
        self.has_cue = True

    def _dictation_say(self, text: str) -> None:
        self.said.append(text)

    def _dictation_cue(self, event: str) -> None:
        self.cues.append(event)

    def _dictation_has_cue(self, _event: str) -> bool:
        return self.has_cue

    def _dictation_notification_path(self) -> Path:
        return self._tmp / "notifications.json"

    def _dictation_app_name(self) -> str:
        return "QUILL"

    def open_notification_target(self, target: str) -> None:
        self.opened.append(target)


@pytest.fixture
def toasts(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    shown: list[dict[str, Any]] = []

    def fake_toast(title: str, body: str, **kwargs: Any) -> object:
        shown.append({"title": title, "body": body, **kwargs})
        return object()

    monkeypatch.setattr("quill.ui.toast.show_toast", fake_toast)
    monkeypatch.setattr(notify, "_held_back", lambda _kind: False)
    monkeypatch.setattr(notify, "_after", lambda function, *args: function(*args))
    return shown


# -- the toast ----------------------------------------------------------------


def test_no_toast_while_the_app_is_in_front(tmp_path, toasts, monkeypatch) -> None:
    monkeypatch.setattr(notify, "app_in_front", lambda: True)
    assert not notify.raise_toast(_Host(tmp_path), tn.transcription_finished("a"))
    assert toasts == []


def test_a_toast_in_the_background_opens_its_target_when_chosen(
    tmp_path, toasts, monkeypatch
) -> None:
    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    host = _Host(tmp_path)
    target = targets.for_transcript(_TID, "job")
    notice = tn.transcription_finished("Episode 212", minutes=58, speakers=3, target=target)
    assert notify.raise_toast(host, notice)
    assert toasts[0]["body"] == "Transcript ready: Episode 212, 58 minutes, 3 speakers"
    toasts[0]["on_click"]()
    assert host.opened == [target]


@pytest.mark.parametrize("switch", [tn.NOTIFY_SETTING, tn.TOASTS_SETTING])
def test_a_switch_off_means_no_toast(tmp_path, toasts, monkeypatch, switch: str) -> None:
    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    host = _Host(tmp_path, **{switch: False})
    assert not notify.raise_toast(host, tn.transcription_finished("a"))
    assert toasts == []


def test_only_the_runner_toasts(tmp_path, toasts, monkeypatch) -> None:
    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    assert not notify.raise_toast(_Host(tmp_path), tn.transcription_failed("a"), ran_here=False)
    assert toasts == []


def test_quiet_hours_hold_back_success_but_never_a_failure(tmp_path, toasts, monkeypatch) -> None:
    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    monkeypatch.setattr(
        notify, "_held_back", lambda kind: kind == tn.quiet_kind(tn.transcription_finished("a"))
    )
    host = _Host(tmp_path, notify_transcription_finished=False)
    assert not notify.raise_toast(host, tn.transcription_finished("a"))
    assert notify.raise_toast(host, tn.transcription_failed("a"))


def test_cast_reads_its_switches_from_its_history(tmp_path, toasts, monkeypatch) -> None:
    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    host = _Host(tmp_path)
    host._podcast_history = SimpleNamespace(toasts_enabled=False)
    assert not notify.raise_toast(host, tn.transcription_finished("a"))


# -- spoken feedback ------------------------------------------------------------


@pytest.mark.parametrize(
    ("mode", "has_cue", "cues", "said"),
    [
        ("sound", True, 1, 1),
        ("sound", False, 0, 1),  # no clip: no tone, the sentence still spoken
        ("speech", True, 0, 1),
        ("both", True, 1, 1),
        ("both", False, 0, 1),
        ("silent", True, 0, 1),  # silent silences the tone, never the result
    ],
)
def test_the_result_is_always_spoken_and_the_setting_chooses_the_tone(
    tmp_path, mode, has_cue, cues, said
) -> None:
    host = _Host(tmp_path, action_feedback=mode)
    host.has_cue = has_cue
    notify.announce_success(host, "Transcribed a.mp3.")
    assert len(host.cues) == cues
    assert len(host.said) == said


def test_an_app_without_the_setting_still_speaks_success(tmp_path) -> None:
    host = _Host(tmp_path)
    notify.announce_success(host, "Transcribed a.mp3.")
    assert host.said == ["Transcribed a.mp3."]
    assert host.cues == ["task_complete"]


# -- the queue's ending -----------------------------------------------------------


def _entry(host: _Host) -> Any:
    from quill.ui.transcription_queue_state import Entry

    job = SimpleNamespace(path=Path("Episode 212.mp3"), timestamps=False)
    entry = Entry(job, host)
    entry.queue_job = SimpleNamespace(id="job-7")
    return entry


@pytest.fixture
def quiet_store(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str]]:
    retargeted: list[tuple[str, str]] = []
    from quill.ui import transcription_queue_outcome as outcome

    monkeypatch.setattr(outcome, "retarget_notice", lambda e, t: retargeted.append((e, t)))
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *a, **k: None)
    return retargeted


def test_a_failure_is_always_spoken_and_toasted_with_the_job(
    tmp_path, toasts, quiet_store, monkeypatch
) -> None:
    from quill.ui.transcription_queue_outcome import report_outcome
    from quill.ui.transcription_queue_state import Result

    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    host = _Host(tmp_path, action_feedback="silent", notify_transcription_finished=False)
    report_outcome(_entry(host), Result(error=RuntimeError("No sound.")), has_worker_result=True)
    assert host.said and host.said[0].startswith("Could not transcribe Episode 212.mp3.")
    assert host.cues == ["windows_dictation_error"]
    assert quiet_store[0][1] == targets.for_transcription_job("job-7")
    assert toasts[0]["title"] == "Transcription failed"
    toasts[0]["on_click"]()
    assert host.opened == ["transcription-job:job-7"]


def test_success_names_the_transcript_and_job_and_is_spoken_under_sound(
    tmp_path, toasts, quiet_store, monkeypatch
) -> None:
    from quill.ui.transcription_queue_outcome import report_outcome
    from quill.ui.transcription_queue_state import Result

    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    transcript = SimpleNamespace(
        words=1804,
        audio_seconds=58 * 60,
        elapsed_seconds=180,
        notice="",
        speakers=3,
        text=lambda _timestamps: "Hello there.",
    )
    host = _Host(tmp_path, action_feedback="sound")
    report_outcome(
        _entry(host), Result(transcript=transcript, output_id=_TID), has_worker_result=True
    )
    # "sound" adds the tone; the sentence carries counts and a place, so it is
    # spoken whatever the setting says (CLAUDE.md feedback channels, GATE-13).
    assert len(host.said) == 1
    assert host.said[0].endswith("Open Notifications to read the transcript.")
    assert host.cues == ["task_complete"]
    assert quiet_store[0][1] == targets.for_transcript(_TID, "job-7")
    assert toasts[0]["body"] == "Transcript ready: Episode 212, 58 minutes, 3 speakers"


def test_quiet_hours_hold_back_the_toast_but_not_the_spoken_result(
    tmp_path, toasts, quiet_store, monkeypatch
) -> None:
    from quill.ui.transcription_queue_outcome import report_outcome
    from quill.ui.transcription_queue_state import Result

    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    monkeypatch.setattr(notify, "_held_back", lambda kind: True)
    transcript = SimpleNamespace(
        words=12,
        audio_seconds=60,
        elapsed_seconds=5,
        notice="",
        speakers=0,
        text=lambda _timestamps: "Hello there.",
    )
    host = _Host(tmp_path, action_feedback="silent")
    report_outcome(
        _entry(host), Result(transcript=transcript, output_id=_TID), has_worker_result=True
    )
    assert len(host.said) == 1  # silent and quiet hours: still said, still brailled
    assert host.cues == []  # silent: no tone
    assert toasts == []  # quiet hours: no toast


# -- speech model downloads -----------------------------------------------------


def test_a_model_download_keeps_a_notice_and_toasts_from_the_runner(
    tmp_path, toasts, monkeypatch
) -> None:
    from quill.core.notifications import load_notifications

    monkeypatch.setattr(notify, "app_in_front", lambda: False)
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *a, **k: None)
    host = _Host(tmp_path)
    notify.remember_runner(host)
    try:
        assert notify.model_download_ended("parakeet-ultra", "Parakeet Ultra")
        from quill.ui.transcription_queue_notices import _NOTICE_WRITER

        _NOTICE_WRITER.submit(lambda: None).result()
        [notice] = load_notifications(path=host._dictation_notification_path())
        assert notice.target == "model-download:parakeet-ultra"
        assert toasts[0]["body"] == "Download finished: Parakeet Ultra is ready to use"
        assert notify.model_download_ended("p", "P", "P could not be downloaded.")
        assert toasts[1]["title"] == "Download failed"
    finally:
        notify.remember_runner(None)


def test_no_runner_no_toast(tmp_path, toasts, monkeypatch) -> None:
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *a, **k: None)
    notify.remember_runner(None)
    assert not notify.model_download_ended("p", "P")
    assert toasts == []


# -- opening in QUILL Cast and Quill Radio ----------------------------------------


@pytest.fixture
def data_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr("quill.core.paths.app_data_dir", lambda: tmp_path)
    return tmp_path


@pytest.fixture
def readers(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    opened: list[dict[str, Any]] = []

    class _Reader:
        def __init__(self, parent: Any, **kwargs: Any) -> None:
            opened.append({"parent": parent, **kwargs})

        def show(self) -> int:
            return 0

    monkeypatch.setattr("quill.ui.transcript_reader.TranscriptReader", _Reader)
    return opened


def _save_transcript(data_dir: Path, text: str) -> None:
    folder = data_dir / "dictation" / "transcripts"
    folder.mkdir(parents=True)
    (folder / f"{_TID}.txt").write_text(text, encoding="utf-8")


@pytest.mark.parametrize(
    ("opener", "app"),
    [
        (notification_open.open_in_cast, "QUILL Cast"),
        (notification_open.open_in_radio, "Quill Radio"),
    ],
)
def test_cast_and_radio_open_a_transcript_quill_made(data_dir, readers, opener, app) -> None:
    _save_transcript(data_dir, "First paragraph.\n\nSecond paragraph.\n")
    host = SimpleNamespace(_announce=_Said(), frame=None)
    opener(host, targets.for_transcript(_TID, "job-1"))
    [reader] = readers
    assert [cue.text for cue in reader["cues"]] == ["First paragraph.", "Second paragraph."]
    assert reader["source_app"] == app  # Open in QUILL is offered
    assert host._announce.lines == []


def test_a_transcript_that_has_gone_is_said(data_dir, readers) -> None:
    host = SimpleNamespace(_announce=_Said(), frame=None)
    notification_open.open_in_cast(host, targets.for_transcript(_TID))
    assert readers == []
    assert host._announce.lines == ["That transcript is no longer available."]


def test_a_failed_job_says_why_and_where_to_retry(data_dir) -> None:
    from quill.core.windows_dictation.file_queue import TranscriptionJob, TranscriptionQueue

    queue = TranscriptionQueue(data_dir)
    job = TranscriptionJob(source_path=str(data_dir / "talk.mp3"), message="The file is empty")
    queue.add([job])
    host = SimpleNamespace(_announce=_Said())
    notification_open.open_in_radio(host, targets.for_transcription_job(job.id))
    [said] = host._announce.lines
    assert said.startswith("talk.mp3 was not transcribed. The file is empty.")
    assert "Transcriptions on This Computer" in said


def test_a_model_download_notice_opens_activity(data_dir) -> None:
    opened: list[str] = []
    host = SimpleNamespace(_announce=_Said(), open_activity=lambda: opened.append("activity"))
    notification_open.open_in_cast(host, targets.for_model_download("parakeet"))
    assert opened == ["activity"]


def test_a_show_notice_still_reaches_the_show_door(data_dir) -> None:
    host = SimpleNamespace(_announce=_Said())
    assert not notification_open.open_transcription_notice(host, "show:abc", source_app="x")


# -- QUILL, QUILL Lite and QUILL Transcribe's own door ------------------------------


class _Editor:
    """The shared mixin's door, as QUILL, QUILL Lite and QUILL Transcribe have it."""

    def __init__(self, data_dir: Path) -> None:
        self.calls: list[object] = []
        self.said: list[str] = []
        self._data_dir = data_dir

    def cmd_open_transcriptions(self) -> None:
        self.calls.append("transcriptions")

    def open_activity(self) -> None:
        self.calls.append("activity")

    def _dictation_say(self, text: str) -> None:
        self.said.append(text)

    def _dictation_data_dir(self) -> Path:
        return self._data_dir

    def _dictation_open_transcript(self, path: Path) -> None:
        self.calls.append(path)


def _door(editor: _Editor, target: str) -> None:
    from quill.ui.windows_dictation_transcribe import DictationTranscribeMixin

    DictationTranscribeMixin.open_notification_target(editor, target)  # type: ignore[arg-type]


def test_the_editors_open_every_kind_of_transcription_notice(tmp_path) -> None:
    editor = _Editor(tmp_path)
    _door(editor, targets.for_transcription_job("job-1"))
    _door(editor, targets.for_model_download("parakeet"))
    _save_transcript(tmp_path, "Hello.")
    _door(editor, targets.for_transcript(_TID, "job-1"))
    _door(editor, f"dictation-transcript:{_TID}")  # a notice from before the job was named
    path = tmp_path / "dictation" / "transcripts" / f"{_TID}.txt"
    assert editor.calls == ["transcriptions", "activity", path, path]
    _door(editor, "dictation-transcript:nonsense")
    assert editor.said == ["This notification has no transcript to open."]
