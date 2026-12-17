"""Transcription and speech-model notices: told once, in words, and every door.

complete.md section 7 (R-NOTIFY), as the accessibility review settled it: a
result is delivered once. In front, it is spoken and brailled and there is no
toast. Elsewhere, the toast is the telling (screen readers read it), and the
sentence is spoken only when no toast was really shown -- toasts off, quiet
hours, Focus Assist. ``action_feedback`` decides only the tone. Failures always
get through, with the next step. A toast chosen under a modal dialog waits for
it. QUILL Cast and Quill Radio can open a transcription notice QUILL raised.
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
        self.background: list[str] = []
        self.cues: list[str] = []
        self.opened: list[str] = []
        self._tmp = tmp_path
        self.has_cue = True

    def _notification_settings(self) -> Any:
        return self.settings

    def _dictation_say(self, text: str) -> None:
        self.said.append(text)

    def _dictation_say_background(self, text: str) -> None:
        self.background.append(text)

    def _dictation_cue(self, event: str) -> None:
        self.cues.append(str(event))

    def _dictation_has_cue(self, _event: str) -> bool:
        return self.has_cue

    def _dictation_notification_path(self) -> Path:
        return self._tmp / "notifications.json"

    def _dictation_app_name(self) -> str:
        return "QUILL"

    def _dictation_notifications_where(self) -> str:
        return "Help, Notifications"

    def open_notification_target(self, target: str) -> None:
        self.opened.append(target)

    @property
    def told(self) -> list[str]:
        """Everything put into words, in front or in the background."""
        return self.said + self.background


@pytest.fixture
def toasts(monkeypatch: pytest.MonkeyPatch) -> list[dict[str, Any]]:
    shown: list[dict[str, Any]] = []

    def fake_toast(title: str, body: str, **kwargs: Any) -> object:
        shown.append({"title": title, "body": body, **kwargs})
        return object()

    monkeypatch.setattr("quill.ui.toast.show_toast", fake_toast)
    monkeypatch.setattr(notify, "_held_back", lambda _kind: False)
    monkeypatch.setattr("quill.ui.quiet_hours_ui.held_back", lambda *_a, **_k: False)
    monkeypatch.setattr(notify, "_accepts_notifications", lambda: True)
    monkeypatch.setattr(notify, "_after", lambda function, *args: function(*args))
    monkeypatch.setattr(notify, "_blocker", lambda _host: None)
    return shown


def _elsewhere(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(notify, "app_in_front", lambda: False)


def _in_front(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(notify, "app_in_front", lambda: True)


@pytest.mark.parametrize(
    ("success", "all_toasts"), [(True, True), (False, True), (True, False), (False, False)]
)
def test_transcribe_switches_survive_restart_and_choose_the_right_notices(
    tmp_path, toasts, monkeypatch, success, all_toasts
):
    """Use the Options handlers, a real saved profile and the actual toast decision."""
    from quill.apps.transcribe_commands import TranscribeCommandsMixin
    from quill.apps.transcribe_files import TranscribeFilesMixin
    from quill.core.transcribe.settings import load_settings

    class Transcribe(TranscribeCommandsMixin, TranscribeFilesMixin):
        def __init__(self):
            self._data_dir = tmp_path
            self._settings = load_settings(tmp_path)

    _elsewhere(monkeypatch)
    app = Transcribe()
    assert app._settings.notify_transcription_finished is True
    assert app._settings.toasts_enabled is True
    app.set_option("notify_transcription_finished", success)
    app.set_option("toasts_enabled", all_toasts)

    reopened = Transcribe()
    assert reopened._notification_settings().notify_transcription_finished is success
    assert reopened._notification_settings().toasts_enabled is all_toasts
    path = tmp_path / "transcribe.json"
    before = path.read_bytes()
    for notice, expected in (
        (tn.transcription_finished("Meeting"), all_toasts and success),
        (tn.download_finished("Speech model"), all_toasts and success),
        (tn.transcription_failed("Meeting", "Try again"), all_toasts),
        (tn.download_failed("Speech model", "Try again"), all_toasts),
    ):
        toasts.clear()
        assert notify.raise_toast(reopened, notice) is expected
        assert len(toasts) == int(expected)
    assert path.read_bytes() == before


# -- the toast ----------------------------------------------------------------


def test_no_toast_while_the_app_is_in_front(tmp_path, toasts, monkeypatch) -> None:
    _in_front(monkeypatch)
    assert not notify.raise_toast(_Host(tmp_path), tn.transcription_finished("a"))
    assert toasts == []


def test_a_toast_says_the_outcome_in_its_title_and_opens_its_target(
    tmp_path, toasts, monkeypatch
) -> None:
    _elsewhere(monkeypatch)
    host = _Host(tmp_path)
    target = targets.for_transcript(_TID, "job")
    notice = tn.transcription_finished("Episode 212", minutes=58, speakers=3, target=target)
    assert notify.raise_toast(host, notice)
    assert toasts[0]["title"] == "Transcript ready"
    assert toasts[0]["body"] == "Episode 212, 58 minutes, 3 speakers"
    toasts[0]["on_click"]()
    assert host.opened == [target]


@pytest.mark.parametrize("switch", [tn.NOTIFY_SETTING, tn.TOASTS_SETTING])
def test_a_switch_off_means_no_toast(tmp_path, toasts, monkeypatch, switch: str) -> None:
    _elsewhere(monkeypatch)
    host = _Host(tmp_path, **{switch: False})
    assert not notify.raise_toast(host, tn.transcription_finished("a"))
    assert toasts == []


def test_only_the_runner_toasts(tmp_path, toasts, monkeypatch) -> None:
    _elsewhere(monkeypatch)
    assert not notify.raise_toast(_Host(tmp_path), tn.transcription_failed("a"), ran_here=False)
    assert toasts == []


def test_quiet_hours_hold_back_success_but_never_a_failure(tmp_path, toasts, monkeypatch) -> None:
    _elsewhere(monkeypatch)
    monkeypatch.setattr(
        notify, "_held_back", lambda kind: kind == tn.quiet_kind(tn.transcription_finished("a"))
    )
    host = _Host(tmp_path, notify_transcription_finished=False)
    assert not notify.raise_toast(host, tn.transcription_finished("a"))
    assert notify.raise_toast(host, tn.transcription_failed("a"))


def test_focus_assist_means_no_toast(tmp_path, toasts, monkeypatch) -> None:
    """A toast Windows would swallow is not raised: the caller speaks instead."""
    _elsewhere(monkeypatch)
    monkeypatch.setattr(notify, "_accepts_notifications", lambda: False)
    assert not notify.raise_toast(_Host(tmp_path), tn.transcription_failed("a"))
    assert toasts == []


# -- whose settings answer (B2) ---------------------------------------------------


def test_quill_hosting_podcasts_reads_its_own_switches_not_casts(tmp_path, toasts, monkeypatch):
    """QUILL with podcasts on carries Cast's history too; QUILL's settings answer."""
    from quill.ui.main_frame_windows_dictation import WindowsDictationCommandsMixin

    class _Quill(_Host):
        _dictation_settings = WindowsDictationCommandsMixin._dictation_settings
        _notification_settings = WindowsDictationCommandsMixin._notification_settings

    _elsewhere(monkeypatch)
    host = _Quill(tmp_path, toasts_enabled=True, action_feedback="speech")
    host._podcast_history = SimpleNamespace(toasts_enabled=False, action_feedback="sound")
    assert notify.setting(host, tn.TOASTS_SETTING) is True
    assert notify.setting(host, "action_feedback", "both") == "speech"
    assert notify.raise_toast(host, tn.transcription_finished("a"))
    assert notify.success_cue(host) == ""  # speech: QUILL's choice, not Cast's sound


def test_a_host_without_the_hook_gets_the_defaults(tmp_path) -> None:
    host = SimpleNamespace(settings=SimpleNamespace(toasts_enabled=False))
    assert notify.setting(host, tn.TOASTS_SETTING, True) is True


# -- told once, in words (B1) -----------------------------------------------------


def test_in_front_it_is_spoken_and_no_toast(tmp_path, toasts, monkeypatch) -> None:
    _in_front(monkeypatch)
    host = _Host(tmp_path)
    assert notify.tell(host, tn.transcription_finished("a"), "Transcribed a.", cue="t") == "spoken"
    assert host.said == ["Transcribed a."]
    assert host.cues == ["t"]
    assert toasts == []


def test_elsewhere_a_shown_toast_is_the_only_telling(tmp_path, toasts, monkeypatch) -> None:
    _elsewhere(monkeypatch)
    host = _Host(tmp_path)
    assert notify.tell(host, tn.transcription_finished("a"), "Transcribed a.", cue="t") == "toast"
    assert host.told == []  # the screen reader reads the toast: not said twice
    assert host.cues == ["t"]  # the tone may still play
    assert len(toasts) == 1


def test_elsewhere_focus_assist_means_it_is_spoken_instead(tmp_path, toasts, monkeypatch) -> None:
    _elsewhere(monkeypatch)
    monkeypatch.setattr(notify, "_accepts_notifications", lambda: False)
    host = _Host(tmp_path)
    assert notify.tell(host, tn.transcription_finished("a"), "Transcribed a.") == "spoken"
    assert toasts == []
    assert host.background == ["Transcribed a."]  # not cutting in (S6)
    assert host.said == []


def test_elsewhere_toasts_off_means_it_is_spoken_instead(tmp_path, toasts, monkeypatch) -> None:
    _elsewhere(monkeypatch)
    host = _Host(tmp_path, toasts_enabled=False)
    assert notify.tell(host, tn.transcription_failed("a"), "Could not transcribe a.") == "spoken"
    assert host.background == ["Could not transcribe a."]


def test_quiet_hours_hold_a_background_success_back_but_never_a_failure(
    tmp_path, toasts, monkeypatch
) -> None:
    """S5: no toast and quiet hours: the success waits in Notifications."""
    _elsewhere(monkeypatch)
    monkeypatch.setattr(notify, "_held_back", lambda kind: True)
    monkeypatch.setattr("quill.ui.quiet_hours_ui.held_back", lambda *_a, **_k: True)
    host = _Host(tmp_path)
    assert notify.tell(host, tn.transcription_finished("a"), "Transcribed a.", cue="t") == "held"
    assert host.told == [] and host.cues == [] and toasts == []
    monkeypatch.setattr(notify, "_accepts_notifications", lambda: False)
    assert notify.tell(host, tn.transcription_failed("a"), "Could not transcribe a.") == "spoken"
    assert host.background == ["Could not transcribe a."]


def test_in_front_quiet_hours_do_not_silence_the_answer(tmp_path, toasts, monkeypatch) -> None:
    _in_front(monkeypatch)
    monkeypatch.setattr(notify, "_held_back", lambda kind: True)
    host = _Host(tmp_path)
    notify.tell(host, tn.transcription_finished("a"), "Transcribed a.")
    assert host.said == ["Transcribed a."]


# -- the tone ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("mode", "has_cue", "tone"),
    [
        ("sound", True, True),
        ("sound", False, False),  # no clip, no tone; the words never depended on it
        ("speech", True, False),
        ("both", True, True),
        ("both", False, False),
        ("silent", True, False),  # silent silences the tone, never the result
    ],
)
def test_action_feedback_chooses_only_the_tone(tmp_path, toasts, monkeypatch, mode, has_cue, tone):
    _in_front(monkeypatch)
    host = _Host(tmp_path, action_feedback=mode)
    host.has_cue = has_cue
    notify.tell(
        host, tn.transcription_finished("a"), "Transcribed a.", cue=notify.success_cue(host)
    )
    assert host.cues == (["task_complete"] if tone else [])
    assert host.said == ["Transcribed a."]


def test_an_app_without_the_setting_plays_the_tone_and_speaks(tmp_path) -> None:
    assert notify.success_cue(_Host(tmp_path)) == "task_complete"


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


def _transcript(**overrides: Any) -> Any:
    values: dict[str, Any] = {
        "words": 1804,
        "audio_seconds": 58 * 60,
        "elapsed_seconds": 180,
        "notice": "",
        "speakers": 3,
        "text": lambda _timestamps: "Hello there.",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _finish(host: _Host, **result: Any) -> None:
    from quill.ui.transcription_queue_outcome import report_outcome
    from quill.ui.transcription_queue_state import Result

    report_outcome(_entry(host), Result(**result), has_worker_result=True)


def test_a_failure_in_front_says_the_reason_and_the_next_step(
    tmp_path, toasts, quiet_store, monkeypatch
) -> None:
    _in_front(monkeypatch)
    host = _Host(tmp_path, action_feedback="silent", notify_transcription_finished=False)
    _finish(host, error=RuntimeError("No sound."))
    [said] = host.said
    assert said.startswith("Could not transcribe Episode 212.mp3.")
    assert said.endswith("Open Progress and choose Retry to try again.")
    assert host.cues == ["windows_dictation_error"]
    assert quiet_store[0][1] == targets.for_transcription_job("job-7")
    assert toasts == []


def test_a_failure_elsewhere_is_one_toast_that_opens_the_job(
    tmp_path, toasts, quiet_store, monkeypatch
) -> None:
    _elsewhere(monkeypatch)
    host = _Host(tmp_path, notify_transcription_finished=False)
    _finish(host, error=RuntimeError("No sound."))
    assert host.told == []
    assert host.cues == ["windows_dictation_error"]
    assert toasts[0]["title"] == "Transcription failed"
    assert "Transcription failed" not in toasts[0]["body"]
    toasts[0]["on_click"]()
    assert host.opened == ["transcription-job:job-7"]


def test_success_in_front_names_speakers_and_where_notifications_is(
    tmp_path, toasts, quiet_store, monkeypatch
) -> None:
    _in_front(monkeypatch)
    host = _Host(tmp_path, action_feedback="sound")
    _finish(host, transcript=_transcript(), output_id=_TID)
    [said] = host.said
    assert "1,804 words, 3 speakers, in " in said
    assert said.endswith("Open Notifications (Help, Notifications) to read the transcript.")
    assert host.cues == ["task_complete"]
    assert quiet_store[0][1] == targets.for_transcript(_TID, "job-7")
    assert toasts == []


def test_one_speaker_is_not_counted(tmp_path, toasts, quiet_store, monkeypatch) -> None:
    _in_front(monkeypatch)
    host = _Host(tmp_path)
    _finish(host, transcript=_transcript(speakers=1), output_id=_TID)
    assert "speaker" not in host.said[0]


def test_success_elsewhere_is_one_toast(tmp_path, toasts, quiet_store, monkeypatch) -> None:
    _elsewhere(monkeypatch)
    host = _Host(tmp_path, action_feedback="both")
    _finish(host, transcript=_transcript(), output_id=_TID)
    assert host.told == []
    assert host.cues == ["task_complete"]
    assert toasts[0]["body"] == "Episode 212, 58 minutes, 3 speakers"


def test_success_elsewhere_under_focus_assist_is_spoken_in_the_background(
    tmp_path, toasts, quiet_store, monkeypatch
) -> None:
    _elsewhere(monkeypatch)
    monkeypatch.setattr(notify, "_accepts_notifications", lambda: False)
    host = _Host(tmp_path, action_feedback="silent")
    _finish(host, transcript=_transcript(), output_id=_TID)
    assert toasts == []
    assert len(host.background) == 1 and host.said == []
    assert host.cues == []


def test_nothing_produced_is_said_and_never_toasted(tmp_path, toasts, quiet_store, monkeypatch):
    _elsewhere(monkeypatch)
    host = _Host(tmp_path)
    _finish(host, transcript=_transcript(text=lambda _t: "  "), output_id=_TID)
    assert host.said and host.said[0].endswith("No transcript text was produced.")
    assert toasts == []


# -- choosing a toast while a dialog is up (S3) ----------------------------------


class _Dialog:
    def __init__(self, title: str) -> None:
        self.title = title
        self.raised = 0

    def GetTitle(self) -> str:  # noqa: N802 - wx's name
        return self.title

    def Raise(self) -> None:  # noqa: N802 - wx's name
        self.raised += 1


def test_a_toast_chosen_under_a_modal_waits_for_it_and_says_so_once(
    tmp_path, toasts, monkeypatch
) -> None:
    import wx

    dialog = _Dialog("Find and Replace")
    blocking = {"now": dialog}
    later: list[Any] = []
    monkeypatch.setattr(notify, "_blocker", lambda _host: blocking["now"])
    monkeypatch.setattr(
        wx, "CallLater", lambda _ms, function, *args: later.append((function, args))
    )
    host = _Host(tmp_path)
    target = targets.for_transcript(_TID, "job-1")
    notify.open_target(host, target)
    assert host.said == ["The transcript opens when you close Find and Replace."]
    assert host.opened == [] and dialog.raised == 1
    blocking["now"] = None
    function, args = later.pop()
    function(*args)
    assert host.opened == [target]
    assert len(host.said) == 1


def test_speech_models_keeps_focus_until_progress_can_open(tmp_path, toasts, monkeypatch):
    import wx

    dialog = _Dialog("Speech Models")
    later = []
    monkeypatch.setattr(notify, "_blocker", lambda _host: dialog)
    monkeypatch.setattr(wx, "CallLater", lambda ms, fn, *args: later.append((fn, args)))
    host = _Host(tmp_path)
    target = targets.for_model_download("download-42")
    notify.open_target(host, target)
    assert dialog.raised == 1
    assert host.said == ["Progress opens when you close Speech Models."]
    assert host.opened == []
    monkeypatch.setattr(notify, "_blocker", lambda _host: None)
    [(fn, args)] = later
    fn(*args)
    assert host.opened == [target]
    assert len(host.said) == 1


def test_a_toast_chosen_with_nothing_in_the_way_opens_at_once(tmp_path, toasts) -> None:
    host = _Host(tmp_path)
    notify.open_target(host, targets.for_transcription_job("job-1"))
    assert host.opened == ["transcription-job:job-1"]


# -- speech model downloads -----------------------------------------------------


def test_a_model_download_keeps_a_notice_and_toasts_from_the_runner(
    tmp_path, toasts, monkeypatch
) -> None:
    from quill.core.notifications import load_notifications

    _elsewhere(monkeypatch)
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *a, **k: None)
    host = _Host(tmp_path)
    said = _Said()
    notify.remember_runner(host)
    try:
        assert notify.model_download_ended("parakeet-ultra", "Parakeet Ultra", say=said) == "toast"
        from quill.ui.transcription_queue_notices import _NOTICE_WRITER

        _NOTICE_WRITER.submit(lambda: None).result()
        [notice] = load_notifications(path=host._dictation_notification_path())
        assert notice.target == "model-download:parakeet-ultra"
        assert toasts[0]["title"] == "Download finished"
        assert toasts[0]["body"] == "Parakeet Ultra is ready to use"
        assert said.lines == []  # the toast was the telling
        failed = notify.model_download_ended("p", "P", "P could not be downloaded.", say=said)
        assert failed == "toast"
        assert toasts[1]["title"] == "Download failed"
    finally:
        notify.remember_runner(None)


def test_a_model_download_in_front_is_said_by_speech_models(tmp_path, toasts, monkeypatch) -> None:
    _in_front(monkeypatch)
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *a, **k: None)
    notify.remember_runner(_Host(tmp_path))
    said = _Said()
    try:
        assert notify.model_download_ended("p", "P", said="P is downloaded.", say=said) == "spoken"
    finally:
        notify.remember_runner(None)
    assert said.lines == ["P is downloaded."]
    assert toasts == []


def test_a_model_download_under_focus_assist_is_said(tmp_path, toasts, monkeypatch):
    _elsewhere(monkeypatch)
    monkeypatch.setattr(notify, "_accepts_notifications", lambda: False)
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *a, **k: None)
    owner = _Host(tmp_path)
    said = _Said()
    result = notify.model_download_ended(
        "p", "P", "No connection.", said="No connection.", say=said, host=owner
    )
    assert result == "spoken"
    assert owner.background == ["No connection. Open Progress and choose Retry."]
    assert said.lines == [] and owner.said == [] and toasts == []


def test_no_runner_no_toast_but_still_said(tmp_path, toasts, monkeypatch) -> None:
    monkeypatch.setattr("quill.ui.outcome_report.keep_outcome", lambda *a, **k: None)
    notify.remember_runner(None)
    said = _Said()
    assert notify.model_download_ended("p", "P", say=said) == "spoken"
    assert toasts == []
    assert said.lines == ["Download finished: P is ready to use"]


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


@pytest.fixture
def progress(monkeypatch):
    from quill.core.work_progress import KIND_MODEL_DOWNLOAD, KIND_TRANSCRIPTION
    from quill.ui import work_progress_commands as commands
    from quill.ui import work_progress_sources as sources

    items = [
        SimpleNamespace(id="job-1", kind=KIND_TRANSCRIPTION),
        SimpleNamespace(id="attempt-2", kind=KIND_MODEL_DOWNLOAD),
        SimpleNamespace(id="attempt-1", kind=KIND_MODEL_DOWNLOAD),
    ]
    selected = []

    def current(host, *, fresh):
        assert fresh
        return items

    def opened(host, *, select):
        selected.append((host, select))

    store = SimpleNamespace(extra=lambda _id: {"model_id": "parakeet"})
    monkeypatch.setattr(commands, "items_for", current)
    monkeypatch.setattr(commands, "open_progress_window", opened)
    monkeypatch.setattr(sources, "source_for", lambda host: SimpleNamespace(store=store))
    return SimpleNamespace(items=items, selected=selected)


def test_a_missing_progress_row_says_why_and_where_to_retry(data_dir, progress):
    from quill.core.windows_dictation.file_queue import TranscriptionJob, TranscriptionQueue

    queue = TranscriptionQueue(data_dir)
    job = TranscriptionJob(source_path=str(data_dir / "talk.mp3"), message="The file is empty")
    queue.add([job])
    host = SimpleNamespace(_announce=_Said())
    notification_open.open_in_radio(host, targets.for_transcription_job(job.id))
    [said] = host._announce.lines
    assert said.startswith("talk.mp3 was not transcribed. The file is empty.")
    assert "Open Progress" in said
    assert progress.selected == []


@pytest.mark.parametrize(
    "opener", [notification_open.open_in_cast, notification_open.open_in_radio]
)
def test_cast_and_radio_open_the_exact_failed_job_and_original_download(opener, progress):
    host = SimpleNamespace(_announce=_Said())
    opener(host, targets.for_transcription_job("job-1"))
    opener(host, targets.for_model_download("attempt-1"))
    assert progress.selected == [(host, "job-1"), (host, "attempt-1")]
    assert host._announce.lines == []


def test_a_show_notice_still_reaches_the_show_door(data_dir) -> None:
    host = SimpleNamespace(_announce=_Said())
    assert not notification_open.open_transcription_notice(host, "show:abc", source_app="x")


# -- QUILL, QUILL Lite and QUILL Transcribe's own door ------------------------------


class _Editor:
    """The shared mixin's door, as QUILL, QUILL Lite and QUILL Transcribe have it."""

    def __init__(self, data_dir: Path) -> None:
        from quill.ui.windows_dictation_transcribe import DictationTranscribeMixin

        self.calls: list[object] = []
        self.said: list[str] = []
        self._data_dir = data_dir
        self._job_name = DictationTranscribeMixin._dictation_job_name.__get__(self)

    def open_transcription_job(self, job_id: str) -> None:
        self.calls.append(("job", job_id))

    def open_activity(self) -> None:
        self.calls.append("activity")

    def _dictation_say(self, text: str) -> None:
        self.said.append(text)

    def _dictation_data_dir(self) -> Path:
        return self._data_dir

    def _dictation_job_name(self, job_id: str) -> str:
        return self._job_name(job_id)

    def _dictation_new_document(self, text: str, name: str) -> None:
        self.calls.append(("document", text, name))


def _door(editor: Any, target: str) -> None:
    from quill.ui.windows_dictation_transcribe import DictationTranscribeMixin

    DictationTranscribeMixin.open_notification_target(editor, target)  # type: ignore[arg-type]


def test_the_editors_open_every_kind_of_transcription_notice(tmp_path, progress) -> None:
    from quill.core.windows_dictation.file_queue import TranscriptionJob, TranscriptionQueue

    job = TranscriptionJob(source_path=str(tmp_path / "Episode 212.mp3"))
    TranscriptionQueue(tmp_path).add([job])
    editor = _Editor(tmp_path)
    _door(editor, targets.for_transcription_job("job-1"))
    _door(editor, targets.for_model_download("attempt-1"))
    _save_transcript(tmp_path, "Hello.")
    _door(editor, targets.for_transcript(_TID, job.id))
    _door(editor, f"dictation-transcript:{_TID}")  # a notice from before the job was named
    assert progress.selected == [(editor, "job-1"), (editor, "attempt-1")]
    assert editor.calls == [
        # A new untitled document named for the recording, never the store's file (S4).
        ("document", "Hello.", "Episode 212.mp3"),
        ("document", "Hello.", "the recording"),
    ]
    _door(editor, "dictation-transcript:nonsense")
    assert editor.said == ["This notification has no transcript to open."]


def test_an_ambiguous_legacy_notice_never_opens_the_wrong_download(progress) -> None:
    editor = SimpleNamespace(said=[])
    editor._dictation_say = editor.said.append
    _door(editor, targets.for_model_download("parakeet"))
    assert editor.said == [notification_open.NOTHING_TO_OPEN]


def test_progress_selects_and_focuses_the_right_job(monkeypatch):
    from quill.ui import work_progress_window as window_module
    from quill.ui.work_progress_window import WorkProgressWindow

    class _List:
        def __init__(self) -> None:
            self.selected: list[int] = []
            self.focused = -1
            self.has_focus = False

        def GetItemCount(self) -> int:  # noqa: N802 - wx's name
            return 3

        def Select(self, index: int, on: bool = True) -> None:  # noqa: N802
            if on:
                self.selected.append(index)

        def Focus(self, index: int) -> None:  # noqa: N802
            self.focused = index

        def EnsureVisible(self, index: int) -> None:  # noqa: N802
            pass

        def SetFocus(self) -> None:  # noqa: N802
            self.has_focus = True

    window = SimpleNamespace(
        _items=[SimpleNamespace(id=letter) for letter in "abc"],
        list=_List(),
        refresh=lambda: None,
        _sync_selected=lambda: None,
        IsIconized=lambda: False,
        Show=lambda: None,
        Raise=lambda: None,
    )
    window.list.GetFirstSelected = lambda: window.list.selected[-1] if window.list.selected else -1
    for name in ("_select_index", "select", "focus_list"):
        setattr(window, name, getattr(WorkProgressWindow, name).__get__(window))
    monkeypatch.setattr(
        window_module,
        "wx",
        SimpleNamespace(
            GetActiveWindow=lambda: None, Window=SimpleNamespace(FindFocus=lambda: None)
        ),
    )
    owner = SimpleNamespace(_work_progress_window=window)
    assert window_module.open_progress(owner, select="b") is window
    assert window.list.selected == [1]
    assert window.list.focused == 1 and window.list.has_focus
    assert not window.select("gone")


def test_failures_and_downloads_land_through_one_function(progress):
    editor = SimpleNamespace()
    assert notify.open_job_progress(editor, "job-1", "transcription")
    assert notify.open_job_progress(editor, "attempt-1", "download")
    assert not notify.open_job_progress(editor, "attempt-1", "transcription")
    assert not notify.open_job_progress(editor, "job-1", "download")
    assert not notify.open_job_progress(editor, "parakeet", "download")
    progress.items.pop(1)
    assert notify.open_job_progress(editor, "parakeet", "download")
    assert not notify.open_job_progress(editor, "attempt-2", "download")
    assert progress.selected == [(editor, "job-1"), (editor, "attempt-1"), (editor, "attempt-1")]
