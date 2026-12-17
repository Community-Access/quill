"""Focus contracts for completion and status changes, independent of a display."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from quill.ui import transcription_notify as notify


def test_status_cell_keeps_identity_focus_and_order_when_jobs_come_and_go(monkeypatch):
    from quill.ui import main_frame_statusbar as status

    focus = []
    events = []

    class Cell:
        def __init__(self, name):
            self.name = name
            self.after = None

        def SetHelpText(self, text):  # noqa: N802
            self.help = text

        def MoveAfterInTabOrder(self, other):  # noqa: N802
            self.after = other.name

        def HasFocus(self):  # noqa: N802
            return focus == [self.name]

        def SetFocus(self):  # noqa: N802
            events.append(("focus", self.name))
            focus[:] = [self.name]

        def Destroy(self):  # noqa: N802
            assert not self.HasFocus()
            events.append(("destroy", self.name))

    monkeypatch.setattr(status, "make_status_cell", lambda _owner, name, _menu: Cell(name))
    names = ["position", "message"]
    owner = SimpleNamespace(
        _wx=SimpleNamespace(EXPAND=1, ALL=2),
        statusbar=Mock(),
        _statusbar_sizer=Mock(),
        _statusbar_items=lambda: list(names),
        _statusbar_help_text=lambda name: "Help for " + name,
        _relayout_statusbar=Mock(),
    )
    for name in ("_focus_statusbar_cell", "_build_statusbar_cells"):
        setattr(owner, name, getattr(status.StatusBarMixin, name).__get__(owner))
    owner._build_statusbar_cells()
    position, message = [cell.button for cell in owner._statusbar_cells]
    position.SetFocus()
    names.insert(0, "progress")
    owner._build_statusbar_cells()
    progress, stayed, same = [cell.button for cell in owner._statusbar_cells]
    assert stayed is position and same is message
    assert position.after == "progress" and message.after == "position"
    assert owner._active_statusbar_cell_index == 1
    assert events == [("focus", "position")]
    progress.SetFocus()
    names.pop(0)
    owner._build_statusbar_cells()
    assert events[-2:] == [("focus", "message"), ("destroy", "progress")]
    assert message.HasFocus() and owner._active_statusbar_cell_index == 1
    owner._statusbar_sizer.Clear.assert_called_with(delete_windows=False)


@pytest.mark.parametrize("focused", ["cancel", "progress", "models"])
@pytest.mark.parametrize("failure", [False, True])
def test_speech_models_moves_only_from_cancel_before_disabling_it(
    tmp_path, monkeypatch, focused, failure
):
    from quill.core import activity
    from quill.ui import dictation_models_dialog as models

    current = [focused]
    moved = []
    spoken = []

    def focus(name):
        moved.append(name)
        current[:] = [name]

    def refresh():
        assert current != ["cancel"]

    monkeypatch.setattr(notify, "_RUNNER", None)
    monkeypatch.setattr(activity, "LOG", activity.ActivityLog())
    monkeypatch.setattr(notify, "app_in_front", lambda: True)
    dialog = SimpleNamespace(
        _recording=None,  # Normal Speech Models outside a recording.
        gauge=Mock(),
        models=SimpleNamespace(SetFocus=lambda: focus("models")),
        progress=SimpleNamespace(HasFocus=lambda: current == ["progress"], SetValue=Mock()),
        use=SimpleNamespace(IsEnabled=lambda: not failure, SetFocus=lambda: focus("use")),
        cancel_download=SimpleNamespace(HasFocus=lambda: current == ["cancel"]),
        _refresh=refresh,
        _announce=spoken.append,
    )
    model = SimpleNamespace(id="one", name="Example", kind="whisper")
    error = OSError("untrusted server text") if failure else None
    models.SpeechModelsDialog._finished(dialog, model, error, "attempt-1")
    if focused == "cancel":
        assert moved == (["models"] if failure else ["models", "use"])
    else:
        assert moved == []
    if focused == "progress":
        dialog.progress.SetValue.assert_not_called()
    [words] = spoken
    assert ("Retry" in words) == failure
    assert "untrusted" not in words


def test_even_a_visible_observer_never_echoes_a_living_runner(monkeypatch):
    from quill.core.work_progress import DONE, KIND_MODEL_DOWNLOAD, RUNNING, WorkItem
    from quill.ui import work_progress_window as view

    owner = SimpleNamespace(
        _states={"a": RUNNING},
        _acted=set(),
        _ran_here=lambda _: False,
        _host=object(),
        IsShown=lambda: True,
        IsActive=lambda: True,
    )
    monkeypatch.setattr(view, "say", Mock())
    monkeypatch.setattr(view, "process_running", lambda pid: pid == 5)
    item = WorkItem("a", KIND_MODEL_DOWNLOAD, "Example", state=DONE, pid=5)
    view.WorkProgressWindow._announce_finished(owner, [item], first=False)
    view.say.assert_not_called()
    monkeypatch.setattr(view, "process_running", lambda _: False)
    view.WorkProgressWindow._announce_finished(owner, [item], first=False)
    view.say.assert_not_called()


@pytest.mark.parametrize(
    ("front", "mode", "cues", "speech"),
    [
        (True, "sound", 1, 0),
        (True, "both", 1, 1),
        (True, "speech", 0, 1),
        (True, "silent", 0, 0),
        (False, "both", 0, 0),
    ],
)
def test_quarters_follow_action_feedback_only_in_front(monkeypatch, front, mode, cues, speech):
    monkeypatch.setattr(notify, "app_in_front", lambda: front)
    host = SimpleNamespace(
        _notification_settings=lambda: SimpleNamespace(action_feedback=mode),
        _dictation_has_cue=lambda event: event == "progress_50",
        _dictation_cue=Mock(),
        _dictation_say_quietly=Mock(),
    )
    notify.report_quarter(host, "Episode", 51)
    assert host._dictation_cue.call_count == cues
    assert host._dictation_say_quietly.call_count == speech


def test_open_transcribe_notice_only_exports_on_request_and_never_overwrites(monkeypatch, tmp_path):
    from quill.apps import transcribe_files

    review = SimpleNamespace(action="", chosen_text="", Destroy=lambda: None)
    monkeypatch.setattr(transcribe_files, "TranscriptReviewDialog", lambda *_, **_reader: review)
    monkeypatch.setattr(transcribe_files.tempfile, "tempdir", str(tmp_path))
    opened = []
    host = SimpleNamespace(
        frame=None, _dictation_run_modal=lambda *_: None, _open_transcript_in_editor=opened.append
    )
    mixin = transcribe_files.TranscribeFilesMixin
    host._review_transcript = mixin._review_transcript.__get__(host)
    mixin._dictation_new_document(host, "First", "Lecture.wav")
    assert host._last_transcript == ("Lecture", "First")
    assert not opened and not list(tmp_path.iterdir())
    review.action = "quill"
    for line in ("First", "Second"):
        mixin._dictation_new_document(host, line, "Lecture.wav")
    assert [p.read_text(encoding="utf-8") for p in opened] == ["First", "Second"]
    assert all(p.parent == tmp_path for p in opened)
